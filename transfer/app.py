#!/usr/bin/env python3
"""Transfer (KodBox) - adlandirilmis odalarda kalici metin/foto/ses/video/dosya saklama + hizli erisim.
Bagimsiz servis: kendi venv'i, kendi portu (8004), veri deposu repo DISINDA (~/kodbox-data).
TEK giris sifresi (KODBOX_PASS); dogru girilince 30 gunluk cerez verilir. Sonra "Odalarim" ekrani:
oda ac (ornek: Ehliyet, Sifreler), icine at, istedigin ogeyi/secilenleri/odayi SEN silersin.
HICBIR SEY OTOMATIK SILINMEZ (KODBOX_TTL=0). Disk dolmasin diye: toplam sinir asilirsa veya bos disk
azsa YENI yukleme reddedilir (eski veriye dokunulmaz).
Ortam: KODBOX_PASS (zorunlu), KODBOX_DATA, KODBOX_TTL (sn, vars. 0 = hic silme),
       KODBOX_MAX_MB (tek dosya), KODBOX_ROOM_MB (oda basina), KODBOX_TOTAL_MB (toplam, vars. 5000),
       KODBOX_MIN_FREE_MB (diskte birakilacak bos alan, vars. 1500)
"""
import os, re, json, time, uuid, hashlib, mimetypes, hmac, shutil, threading, unicodedata
from collections import defaultdict, deque
from flask import Flask, request, jsonify, send_file, abort, Response
from werkzeug.exceptions import HTTPException

DATA = os.environ.get("KODBOX_DATA", os.path.expanduser("~/kodbox-data"))
PASS = os.environ.get("KODBOX_PASS", "")
TOTAL_MB = int(os.environ.get("KODBOX_TOTAL_MB", 5000))
MIN_FREE_MB = int(os.environ.get("KODBOX_MIN_FREE_MB", 1500))
SESSION_DAYS = 30
TTL = int(os.environ.get("KODBOX_TTL", 0))          # 0 = hicbir sey otomatik silinmez
MAX_MB = int(os.environ.get("KODBOX_MAX_MB", 500))
ROOM_MB = int(os.environ.get("KODBOX_ROOM_MB", 2000))
NAME_RE = re.compile(r"^[\w \-.,()]{1,40}$")          # harf (Turkce dahil), rakam, bosluk, - _ . , ( )
META = "_room.json"
ITEM_RE = re.compile(r"^[0-9a-f]{12}\.json$")
INLINE_OK = ("image/", "audio/", "video/")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024
os.makedirs(DATA, exist_ok=True)
hits = defaultdict(lambda: deque(maxlen=300))
fails = defaultdict(lambda: deque(maxlen=5))


def client_ip():
    return request.headers.get("X-Real-IP", request.remote_addr)


def _key():
    return hashlib.sha256(("kodbox|" + PASS).encode()).digest()   # sifre degisince eski oturumlar gecersiz


def make_token():
    exp = str(int(time.time()) + SESSION_DAYS * 86400)
    return exp + "." + hmac.new(_key(), exp.encode(), "sha256").hexdigest()


def valid_token(t):
    try:
        exp, sig = (t or "").split(".", 1)
        good = hmac.new(_key(), exp.encode(), "sha256").hexdigest()
        return hmac.compare_digest(sig, good) and int(exp) > time.time()
    except Exception:
        return False


@app.before_request
def gate():
    """/api/* icin giris cerezi sart (indirme/onizleme baglantilari da cerezle calisir)."""
    if request.path.startswith(("/api/", "/meta/")):
        if not PASS:
            abort(503, "Sunucuda KODBOX_PASS ayarlanmamis")
        if not valid_token(request.cookies.get("kb", "")):
            abort(401, "Giris gerekli")


@app.errorhandler(HTTPException)
def err(e):
    return Response(e.description or e.name, status=e.code, mimetype="text/plain")


@app.post("/auth/login")
def login():
    if not PASS:
        abort(503, "Sunucuda KODBOX_PASS ayarlanmamis")
    ip, now = client_ip(), time.time()
    q = fails[ip]
    if len(q) == q.maxlen and now - q[0] < 900:
        abort(429, "Cok fazla hatali deneme, 15 dakika bekle")
    given = str((request.get_json(silent=True) or {}).get("pass", ""))
    if not hmac.compare_digest(given.encode(), PASS.encode()):
        q.append(now)
        time.sleep(0.5)
        abort(401, "Sifre yanlis")
    r = jsonify(ok=True)
    r.set_cookie("kb", make_token(), max_age=SESSION_DAYS * 86400, httponly=True, samesite="Lax",
                 secure=request.headers.get("X-Forwarded-Proto") == "https")
    return r


@app.get("/auth/me")
def me():
    return jsonify(ok=bool(PASS) and valid_token(request.cookies.get("kb", "")))


@app.post("/auth/logout")
def logout():
    r = jsonify(ok=True)
    r.delete_cookie("kb")
    return r


def total_bytes():
    t = 0
    for root, _, files in os.walk(DATA):
        t += sum(os.path.getsize(os.path.join(root, f)) for f in files if f.endswith(".bin"))
    return t


def safe_name(n, maxlen=120):
    """Dosya/baslik adi: Turkce karakter korunur, tehlikeli karakterler atilir."""
    n = unicodedata.normalize("NFKC", str(n or ""))
    n = re.sub(r'[\x00-\x1f\x7f/\\:*?"<>|]', "", n).strip().strip(".").strip()
    return n[:maxlen]


def clean_note(n):
    """Medya altindaki not: satir sonlari korunur, kontrol karakterleri atilir, en fazla 1000 karakter."""
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(n or "")).strip()[:1000]


def fold(s):
    """Arama icin: buyuk/kucuk ve Turkce aksan farki yok (sifre = Şifre = ŞIFRE)."""
    s = str(s or "").replace("İ", "i").replace("I", "i").replace("ı", "i").lower()
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


def room_key(name):
    # I / i / İ / ı hepsi ayni sayilir: "Işık" = "ışık" = "ISIK"
    return name.replace("İ", "i").replace("I", "i").replace("ı", "i").casefold()


def room(code, create=False):
    name = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", code or "")).strip()
    if not NAME_RE.match(name):
        abort(400, "Oda adi 1-40 karakter olmali (harf, rakam, bosluk, - _ . , ( ))")
    ip = client_ip()
    q, now = hits[ip], time.time()
    q.append(now)
    if len(q) == q.maxlen and now - q[0] < 60:
        abort(429, "Cok fazla istek")
    d = os.path.join(DATA, hashlib.sha256(room_key(name).encode()).hexdigest()[:32])
    if create:
        os.makedirs(d, exist_ok=True)
        m = os.path.join(d, META)
        if not os.path.exists(m):
            with open(m, "w", encoding="utf-8") as fh:
                json.dump({"name": name, "t": time.time()}, fh, ensure_ascii=False)
    return d


def room_name(d, fallback=""):
    try:
        with open(os.path.join(d, META), encoding="utf-8") as fh:
            return json.load(fh).get("name", fallback)
    except Exception:
        return fallback


def cleanup(d):
    if not TTL:
        return
    now = time.time()
    for f in os.listdir(d):
        if f == META:
            continue
        p = os.path.join(d, f)
        if now - os.path.getmtime(p) > TTL:
            try: os.remove(p)
            except OSError: pass


def items(d):
    cleanup(d)
    out = []
    for f in os.listdir(d):
        if ITEM_RE.match(f):
            try:
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    out.append(json.load(fh))
            except Exception:
                pass
    return sorted(out, key=lambda m: m["t"], reverse=True)


def used_bytes(d):
    return sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d) if f.endswith(".bin"))


def purge_all():
    """Sadece KODBOX_TTL > 0 ise sure dolanlari siler. Varsayilanda (TTL=0) HICBIR SEY silmez."""
    if not TTL:
        return
    for r in os.listdir(DATA):
        d = os.path.join(DATA, r)
        if os.path.isdir(d):
            cleanup(d)


def _janitor():
    while True:
        try: purge_all()
        except Exception: pass
        time.sleep(3600)


if TTL and not os.environ.get("KODBOX_NO_JANITOR"):
    threading.Thread(target=_janitor, daemon=True).start()


@app.after_request
def hdr(r):
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Cache-Control"] = "no-store"
    return r


@app.get("/meta/rooms")
def rooms():
    out = []
    for r in os.listdir(DATA):
        d = os.path.join(DATA, r)
        if not os.path.isfile(os.path.join(d, META)):
            continue
        its = [f for f in os.listdir(d) if ITEM_RE.match(f)]
        last = max([os.path.getmtime(os.path.join(d, f)) for f in its] or [os.path.getmtime(os.path.join(d, META))])
        out.append({"name": room_name(d), "count": len(its), "size": used_bytes(d), "last": last})
    out.sort(key=lambda x: (-x["last"], x["name"].casefold()))
    return jsonify(rooms=out, total=total_bytes(), limit=TOTAL_MB * 1024 * 1024)


@app.post("/meta/rooms")
def new_room():
    name = str((request.get_json(silent=True) or {}).get("name", ""))
    d = room(name, create=True)
    return jsonify(ok=True, name=room_name(d, name.strip()))


@app.get("/api/<code>")
def lst(code):
    d = room(code)
    if not os.path.isdir(d):
        return jsonify(items=[], used=0, quota=ROOM_MB * 1024 * 1024, total=total_bytes(),
                       limit=TOTAL_MB * 1024 * 1024, ttl=TTL, name=code)
    return jsonify(items=items(d), used=used_bytes(d), quota=ROOM_MB * 1024 * 1024, total=total_bytes(),
                   limit=TOTAL_MB * 1024 * 1024, ttl=TTL, name=room_name(d, code))


@app.delete("/api/<code>")
def delete_room(code):
    d = room(code)
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
    return jsonify(ok=True)


@app.post("/api/<code>/delete")
def delete_many(code):
    d = room(code)
    ids = (request.get_json(silent=True) or {}).get("ids", [])
    n = 0
    for i in ids if isinstance(ids, list) else []:
        if isinstance(i, str) and re.fullmatch(r"[0-9a-f]{12}", i):
            for ext in (".json", ".bin"):
                try:
                    os.remove(os.path.join(d, i + ext)); n += 1
                except OSError:
                    pass
    return jsonify(ok=True, silinen=n)


@app.post("/api/<code>/text")
def add_text(code):
    d = room(code, create=True)
    body = request.get_json(silent=True) or {}
    text = body.get("text", "")
    if not text.strip() or len(text) > 200_000:
        abort(400, "Bos veya cok uzun metin")
    meta = {"id": uuid.uuid4().hex[:12], "kind": "text", "text": text, "t": time.time()}
    title = safe_name(body.get("name", ""), 80)
    if title:
        meta["name"] = title
    with open(os.path.join(d, meta["id"] + ".json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh)
    return jsonify(ok=True)


@app.post("/api/<code>/file")
def add_file(code):
    d = room(code, create=True)
    n = request.content_length or 0
    if total_bytes() + n > TOTAL_MB * 1024 * 1024:
        abort(Response("Sunucunun toplam alani dolu. Bir seyleri silmeden yukleme yapilamaz.", status=507, mimetype="text/plain"))
    if shutil.disk_usage(DATA).free - n < MIN_FREE_MB * 1024 * 1024:
        abort(Response("Sunucuda yeterli bos disk yok", status=507, mimetype="text/plain"))
    for f in request.files.getlist("f"):
        if used_bytes(d) + n > ROOM_MB * 1024 * 1024:
            abort(413, "Bu odanin alani dolu, bir seyleri sil")
        name = safe_name(f.filename) or "dosya"
        title = safe_name(request.form.get("name", ""))
        if title:                                   # baslik verildiyse uzanti korunur
            name = title if os.path.splitext(title)[1] else title + os.path.splitext(name)[1]
        note = clean_note(request.form.get("note", ""))
        mime = f.mimetype if f.mimetype and f.mimetype != "application/octet-stream" \
            else (mimetypes.guess_type(name)[0] or "application/octet-stream")
        i = uuid.uuid4().hex[:12]
        path = os.path.join(d, i + ".bin")
        f.save(path)
        with open(os.path.join(d, i + ".json"), "w", encoding="utf-8") as fh:
            meta = {"id": i, "kind": "file", "name": name, "mime": mime,
                    "size": os.path.getsize(path), "t": time.time()}
            if note:
                meta["note"] = note
            json.dump(meta, fh)
    return jsonify(ok=True)


@app.patch("/api/<code>/<iid>")
def rename(code, iid):
    d = room(code)
    if not re.fullmatch(r"[0-9a-f]{12}", iid):
        abort(404)
    path = os.path.join(d, iid + ".json")
    try:
        with open(path, encoding="utf-8") as fh:
            meta = json.load(fh)
    except (OSError, ValueError):
        abort(404)
    body = request.get_json(silent=True) or {}
    if "name" in body:
        if meta.get("kind") == "file":
            nn = safe_name(body["name"])
            if not nn:
                abort(400, "Ad bos olamaz")
            ext = os.path.splitext(meta.get("name", ""))[1]
            if ext and not os.path.splitext(nn)[1]:
                nn += ext                          # "ehliyet" -> "ehliyet.jpg" (uzanti korunur)
            meta["name"] = nn
        else:
            nn = safe_name(body["name"], 80)       # metinde ad = baslik, bos birakilirsa kalkar
            if nn: meta["name"] = nn
            else: meta.pop("name", None)
    if "note" in body:
        note = clean_note(body["note"])
        if note: meta["note"] = note
        else: meta.pop("note", None)
    if "text" in body and meta.get("kind") == "text":
        t = str(body["text"])
        if not t.strip() or len(t) > 200_000:
            abort(400, "Metin bos veya cok uzun")
        meta["text"] = t
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(meta, fh)
    os.replace(tmp, path)
    return jsonify(ok=True, name=meta.get("name", ""), note=meta.get("note", ""))


@app.get("/meta/search")
def search_all():
    q = fold(request.args.get("q", "").strip())
    if len(q) < 2:
        return jsonify(results=[], more=False)
    out = []
    for r in os.listdir(DATA):
        d = os.path.join(DATA, r)
        if not os.path.isfile(os.path.join(d, META)):
            continue
        rn = room_name(d)
        for f in os.listdir(d):
            if not ITEM_RE.match(f):
                continue
            try:
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    m = json.load(fh)
            except Exception:
                continue
            if q in fold(" ".join([m.get("name", ""), m.get("note", ""), m.get("text", ""), m.get("mime", "")])):
                out.append({"room": rn, "id": m.get("id"), "kind": m.get("kind"), "name": m.get("name", ""),
                            "snippet": (m.get("text") or "")[:90], "note": (m.get("note") or "")[:90], "mime": m.get("mime", ""),
                            "size": m.get("size", 0), "t": m.get("t", 0)})
    out.sort(key=lambda x: -x["t"])
    return jsonify(results=out[:100], more=len(out) > 100)


@app.get("/api/<code>/<iid>")
def get_file(code, iid):
    d = room(code)
    if not re.fullmatch(r"[0-9a-f]{12}", iid):
        abort(404)
    try:
        with open(os.path.join(d, iid + ".json"), encoding="utf-8") as fh:
            meta = json.load(fh)
        mime = meta.get("mime", "application/octet-stream")
        inline = request.args.get("inline") == "1" and mime.startswith(INLINE_OK) and "svg" not in mime
        return send_file(os.path.join(d, iid + ".bin"), mimetype=mime if inline else "application/octet-stream",
                         as_attachment=not inline, download_name=meta["name"], conditional=True)
    except (OSError, KeyError):
        abort(404)


@app.delete("/api/<code>/<iid>")
def delete(code, iid):
    d = room(code)
    if not re.fullmatch(r"[0-9a-f]{12}", iid):
        abort(404)
    for ext in (".json", ".bin"):
        try: os.remove(os.path.join(d, iid + ext))
        except OSError: pass
    return jsonify(ok=True)


PAGE = r"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0f172a"><title>Transfer</title>
<style>
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;margin:0;background:#0f172a;color:#e2e8f0}
main{max-width:720px;margin:0 auto;padding:14px;padding-bottom:90px}h1{font-size:20px;margin:6px 0 12px}h2{font-size:18px;margin:0}
input,textarea,button,select{font:inherit;border-radius:10px;border:1px solid #334155;background:#1e293b;color:inherit;padding:11px;width:100%}
select{padding:10px 8px;min-width:0}
button{background:#2563eb;border:0;cursor:pointer;font-weight:600}button.g{background:#334155}button.r{background:#7f1d1d}
.row{display:flex;gap:8px;margin:8px 0}.row>*{flex:1;min-width:0}.row>button{flex:0 0 auto;width:auto;padding:11px 16px}
.card{background:#1e293b;border-radius:12px;padding:12px;margin:8px 0;word-break:break-word}
.card pre{white-space:pre-wrap;margin:0 0 8px;font:inherit}.meta{font-size:12px;color:#94a3b8}
.drop{border:2px dashed #475569;border-radius:12px;padding:16px;text-align:center;color:#94a3b8;margin:8px 0}
.drop.on{border-color:#2563eb;color:#e2e8f0}small{color:#94a3b8}a{color:#60a5fa;text-decoration:none}
img.pv,video.pv{width:100%;max-height:60vh;object-fit:contain;border-radius:8px;background:#000;margin:6px 0}audio{width:100%;margin:6px 0}
.tabs{display:flex;gap:6px;overflow-x:auto;margin:10px 0}.tabs button{width:auto;flex:0 0 auto;padding:7px 12px;background:#334155;font-size:13px}.tabs button.on{background:#2563eb}
.bar{height:6px;background:#334155;border-radius:3px;overflow:hidden;margin:6px 0;display:none}.bar i{display:block;height:100%;background:#22c55e;width:0}
.btns{display:flex;gap:6px}.btns>*{flex:1}.btns a button{width:100%}.btns button{padding:9px 6px}
.room{cursor:pointer;display:flex;align-items:center;gap:10px}.room b{font-size:16px}.room .ic{font-size:26px}
.head{display:flex;align-items:center;gap:8px;margin:6px 0}.head h2{flex:1;word-break:break-word}.head button{width:auto;flex:0 0 auto;padding:8px 12px;font-size:13px}
pre.code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;word-break:break-all;font-size:14px}
.note{margin:6px 0 8px;padding:8px 10px;background:#0f172a;border-radius:8px;font-size:14px;white-space:pre-wrap;color:#cbd5e1}
details summary{cursor:pointer;color:#94a3b8;font-size:13px;margin:6px 0}
.sel{display:flex;gap:10px;align-items:flex-start}.sel input[type=checkbox]{width:24px;height:24px;flex:0 0 auto;margin-top:2px}.sel>div{flex:1;min-width:0}
#selbar{position:fixed;left:0;right:0;bottom:0;background:#0b1220;border-top:1px solid #334155;padding:10px 14px;display:none;gap:8px;z-index:5}
#selbar button{flex:1}
</style></head><body><main>
<h1>📦 Transfer</h1>

<div id="login" style="display:none">
<small>Giriş şifresini yaz. Bu cihazda 30 gün hatırlanır.</small>
<div class="row"><input id="pw" type="password" placeholder="Giriş şifresi" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false">
<button class="g" id="eye" type="button">Göster</button></div>
<div class="row"><button id="lg" type="button">Giriş</button></div>
<div id="lgst" class="meta"></div></div>

<div id="app" style="display:none">

<div id="rooms">
<small>Odalarım — her iş için ayrı oda aç (ör. Ehliyet, Şifreler). İçindekileri sen silmedikçe silinmez.</small>
<div class="row"><input id="nr" placeholder="Yeni oda adı (ör. Şifreler)" autocapitalize="sentences" autocomplete="off" spellcheck="false">
<button id="mk">Aç</button></div>
<div id="rst" class="meta"></div>
<div class="row"><input id="rq" type="search" placeholder="🔎 Oda veya içerik ara…" autocomplete="off" spellcheck="false">
<select id="rs" style="flex:0 0 42%"><option value="new">Son kullanılan</option><option value="old">En eski</option><option value="az">Ad A → Z</option><option value="size">Boyut ↓</option><option value="count">Öğe sayısı ↓</option></select></div>
<div id="rlist"></div>
<div id="rfind"></div>
<div id="rinfo" class="meta" style="margin-top:12px"></div>
<div class="meta" style="margin-top:8px"><a href="#" id="out">Çıkış</a> · <a href="https://hakanerbasss.github.io/cv/">← CV</a></div>
</div>

<div id="box" style="display:none">
<div class="head"><button class="g" id="back">← Odalar</button><h2 id="rt"></h2><button class="g" id="selb">Seç</button><button class="r" id="delroom">Odayı sil</button></div>
<input id="ttl" placeholder="Başlık (ör. Fingerprint kodu)" autocomplete="off" style="margin-bottom:6px">
<textarea id="txt" rows="2" placeholder="Kopyalanacak metin / kod / link…"></textarea>
<div class="row"><button id="send">Notu kaydet</button><button class="g" id="paste">Yapıştır</button></div>
<div class="drop" id="drop">Dosyaları bırak veya <a href="#" id="pick">seç</a> (foto, ses, video, her şey)<input type="file" id="file" multiple hidden></div>
<details><summary>Başlık / not ekle (isteğe bağlı)</summary>
<input id="mtt" placeholder="Başlık (tek dosya yüklerken)" autocomplete="off" style="margin-bottom:6px">
<textarea id="mnt" rows="2" placeholder="Not — ör. ilkokul resmim, 3. sınıf (altında görünür, aramada bulunur)"></textarea></details>
<div class="bar" id="bar"><i id="bi"></i></div><div id="st" class="meta"></div>

<input id="q" type="search" placeholder="🔎 Bu odada ara (ad, not, metin)…" autocomplete="off" spellcheck="false" style="margin-top:10px">
<div class="row"><select id="sortS"><option value="new">Sırala: Yeni → eski</option><option value="old">Eski → yeni</option><option value="az">Ad A → Z</option><option value="za">Ad Z → A</option><option value="big">Boyut: büyük → küçük</option><option value="small">Boyut: küçük → büyük</option></select></div>
<div class="row"><select id="dateS"><option value="all">Tarih: hepsi</option><option value="today">Bugün</option><option value="7">Son 7 gün</option><option value="30">Son 30 gün</option><option value="year">Bu yıl</option><option value="custom">Özel aralık…</option></select>
<select id="sizeS"><option value="all">Boyut: hepsi</option><option value="s1">1 MB altı</option><option value="s2">1–10 MB</option><option value="s3">10–100 MB</option><option value="s4">100 MB üstü</option></select></div>
<div class="row" id="drange" style="display:none"><input type="date" id="d1"><input type="date" id="d2"></div>
<div class="tabs" id="tabs"></div><div id="cnt" class="meta"></div><div id="list"></div><div id="info" class="meta" style="margin-top:10px"></div>
</div>
</div>
</main>
<div id="ed" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.65);z-index:20;align-items:center;justify-content:center;padding:16px">
<div class="card" style="width:100%;max-width:520px;margin:0"><b id="edt">Düzenle</b>
<input id="edn" placeholder="Başlık / ad" autocomplete="off" style="margin:8px 0">
<textarea id="edtx" rows="5" placeholder="Metin" style="display:none;margin-bottom:8px"></textarea>
<textarea id="edo" rows="4" placeholder="Not — ör. ilkokul resmim, 3. sınıf"></textarea>
<div id="edm" class="meta" style="margin:6px 0"></div>
<div class="btns"><button id="eds">Kaydet</button><button class="g" id="edx">İptal</button></div></div></div>
<div id="selbar"><button class="g" id="selall">Hepsini seç</button><button class="r" id="seldel">Sil (0)</button><button class="g" id="selx">İptal</button></div>
<script>
const $=s=>document.querySelector(s);let room="",timer,all=[],filter="all",sig="",selMode=false,sel=new Set(),ROOMS=[],ft;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const fold=s=>String(s||"").replace(/[İIı]/g,"i").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"");
const api=p=>"/api/"+encodeURIComponent(room)+p;
const sz=n=>n>1e9?(n/1e9).toFixed(2)+" GB":n>1e6?(n/1e6).toFixed(1)+" MB":Math.ceil(n/1e3)+" KB";
const dt=t=>new Date(t*1000).toLocaleString("tr-TR",{day:"2-digit",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit"});
const type=x=>x.kind=="text"?"text":x.mime.startsWith("image/")?"img":x.mime.startsWith("video/")?"video":x.mime.startsWith("audio/")?"audio":"file";
const icon=x=>({text:"📝",img:"🖼️",video:"🎬",audio:"🎵",file:"📄"}[x.kind=="text"?"text":type(x)]);
const setHtml=(el,h)=>{if(el.__h!==h){el.innerHTML=h;el.__h=h}};
const TABS=[["all","Hepsi"],["text","Metin"],["img","Foto"],["audio","Ses"],["video","Video"],["file","Dosya"]];

function showLogin(msg){clearInterval(timer);$("#app").style.display="none";$("#login").style.display="block";$("#selbar").style.display="none";if(msg)$("#lgst").textContent=msg}
function showApp(){$("#login").style.display="none";$("#app").style.display="block"}
async function bad(r){if(r.status==401){showLogin("Oturum bitti, tekrar giriş yap");return true}return false}

/* ---- Odalar listesi: arama + sıralama ---- */
function renderRooms(){const q=fold($("#rq").value.trim()),so=$("#rs").value;
const a=ROOMS.filter(x=>!q||fold(x.name).includes(q));
a.sort(so=="az"?(p,o)=>p.name.localeCompare(o.name,"tr"):so=="size"?(p,o)=>o.size-p.size:so=="count"?(p,o)=>o.count-p.count:so=="old"?(p,o)=>p.last-o.last:(p,o)=>o.last-p.last);
$("#rlist").innerHTML=a.map(x=>`<div class="card room" data-n="${esc(x.name)}" onclick="openRoom(this.dataset.n)"><span class="ic">📁</span><div><b>${esc(x.name)}</b><div class="meta">${x.count} öğe · ${sz(x.size)} · ${dt(x.last)}</div></div></div>`).join("")
||(ROOMS.length?'<p class="meta">Bu aramayla eşleşen oda yok.</p>':'<p class="meta">Henüz oda yok. Yukarıdan bir ad yazıp "Aç"a bas.</p>')}
async function loadRooms(){clearInterval(timer);room="";selMode=false;sel.clear();$("#selbar").style.display="none";
$("#box").style.display="none";$("#rooms").style.display="block";history.replaceState(null,"",location.pathname);$("#rq").value="";$("#rfind").innerHTML="";
try{const r=await fetch("/meta/rooms");if(await bad(r))return;const j=await r.json();ROOMS=j.rooms;renderRooms();
$("#rinfo").textContent=`Sunucu: ${sz(j.total)} / ${sz(j.limit)} kullanıldı · hiçbir şey otomatik silinmez`}catch(e){}}
$("#rs").onchange=renderRooms;
$("#rq").addEventListener("input",()=>{renderRooms();clearTimeout(ft);const q=$("#rq").value.trim();if(q.length<2){$("#rfind").innerHTML="";return}
ft=setTimeout(async()=>{try{const r=await fetch("/meta/search?q="+encodeURIComponent(q));if(await bad(r))return;const j=await r.json();
$("#rfind").innerHTML=j.results.length?`<div class="meta" style="margin:12px 0 4px">Odaların içinde bulunanlar${j.more?" (ilk 100)":""}</div>`+j.results.map(x=>`<div class="card room" data-n="${esc(x.room)}" onclick="openRoom(this.dataset.n,$('#rq').value)"><span class="ic">${icon(x)}</span><div><b>${esc(x.name||x.snippet||"(adsız)")}</b><div class="meta">📁 ${esc(x.room)} · ${dt(x.t)}${x.kind=="file"?" · "+sz(x.size):""}</div>${x.note?`<div class="meta">📝 ${esc(x.note)}</div>`:""}</div></div>`).join(""):""}catch(e){}},300)});
$("#mk").onclick=async()=>{const n=$("#nr").value.trim();if(!n)return;
const r=await fetch("/meta/rooms",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:n})});
if(await bad(r))return;if(!r.ok){$("#rst").textContent=await r.text();return}$("#rst").textContent="";$("#nr").value="";openRoom((await r.json()).name)};
$("#nr").onkeydown=e=>{if(e.key=="Enter")$("#mk").click()};

/* ---- Oda ---- */
function resetFilters(q){$("#q").value=q||"";$("#sortS").value="new";$("#dateS").value="all";$("#sizeS").value="all";$("#d1").value="";$("#d2").value="";$("#drange").style.display="none";filter="all"}
window.openRoom=(n,q)=>{room=n;history.replaceState(null,"","#"+encodeURIComponent(n));$("#rooms").style.display="none";$("#box").style.display="block";
$("#rt").textContent=n;selMode=false;sel.clear();resetFilters(q);sig="";all=[];$("#list").innerHTML="";$("#st").textContent="";load();clearInterval(timer);timer=setInterval(load,3000)};
$("#back").onclick=loadRooms;
function tabs(){setHtml($("#tabs"),TABS.map(([k,v])=>`<button class="${k==filter?"on":""}" onclick="filter='${k}';render(true)">${v}</button>`).join(""))}
function selUi(){$("#selbar").style.display=selMode?"flex":"none";$("#seldel").textContent=`Sil (${sel.size})`;$("#selb").textContent=selMode?"Seçimi kapat":"Seç"}
function isActive(){return $("#q").value.trim()||$("#dateS").value!="all"||$("#sizeS").value!="all"||filter!="all"}
window.clr=()=>{resetFilters("");render(true)};
function view(){const q=fold($("#q").value.trim()),ds=$("#dateS").value,ss=$("#sizeS").value,so=$("#sortS").value,MB=1048576,day=864e5,now=Date.now();let t0=0,t1=Infinity;
if(ds=="today"){const d=new Date();d.setHours(0,0,0,0);t0=d.getTime()}else if(ds=="7")t0=now-7*day;else if(ds=="30")t0=now-30*day;
else if(ds=="year")t0=new Date(new Date().getFullYear(),0,1).getTime();
else if(ds=="custom"){if($("#d1").value)t0=new Date($("#d1").value+"T00:00:00").getTime();if($("#d2").value)t1=new Date($("#d2").value+"T23:59:59").getTime()}
const S=x=>x.kind=="text"?x.text.length:x.size,N=x=>x.name||(x.text||"").slice(0,40);
const a=all.filter(x=>{if(filter!="all"&&type(x)!=filter)return false;const t=x.t*1000;if(t<t0||t>t1)return false;const s=S(x);
if(ss=="s1"&&!(s<MB))return false;if(ss=="s2"&&!(s>=MB&&s<10*MB))return false;if(ss=="s3"&&!(s>=10*MB&&s<100*MB))return false;if(ss=="s4"&&!(s>=100*MB))return false;
if(q&&!fold((x.name||"")+" "+(x.note||"")+" "+(x.text||"")+" "+(x.mime||"")).includes(q))return false;return true});
a.sort(so=="old"?(p,o)=>p.t-o.t:so=="az"?(p,o)=>N(p).localeCompare(N(o),"tr"):so=="za"?(p,o)=>N(o).localeCompare(N(p),"tr"):so=="big"?(p,o)=>S(o)-S(p):so=="small"?(p,o)=>S(p)-S(o):(p,o)=>o.t-p.t);
return a}
function render(force){const a=view();
const s=[filter,selMode,[...sel].join(),$("#q").value,$("#sortS").value,$("#dateS").value,$("#sizeS").value,$("#d1").value,$("#d2").value,all.map(x=>x.id+"|"+(x.name||"")+"|"+(x.note||"")).join()].join("¦");
if(!force&&s==sig)return;sig=s;tabs();selUi();
setHtml($("#cnt"),`${a.length} / ${all.length} öğe`+(isActive()?` · <a href="#" onclick="clr();return false">Filtreleri temizle</a>`:""));
setHtml($("#list"),a.map(x=>{const t=type(x),u=api("/"+x.id);let b;
const acts=selMode?"":`<button class="g" onclick="ren('${x.id}')">Düzenle</button><button class="r" onclick="del('${x.id}')">Sil</button>`;
if(t=="text")b=`${x.name?`<b>${esc(x.name)}</b><br>`:""}<pre${x.text.length<=200&&!x.text.includes("\n")?' class="code"':""}>${esc(x.text)}</pre>${x.note?`<div class="note">${esc(x.note)}</div>`:""}<div class="btns"><button onclick="cp('${x.id}',this)">Kopyala</button>${acts}</div>`;
else{const pv=t=="img"?`<a href="${u}?inline=1" target="_blank"><img class="pv" loading="lazy" src="${u}?inline=1"></a>`
:t=="video"?`<video class="pv" controls preload="metadata" src="${u}?inline=1"></video>`
:t=="audio"?`<audio controls preload="none" src="${u}?inline=1"></audio>`:"";
b=`<b>${esc(x.name)}</b> <span class="meta">${sz(x.size)}</span>${pv}${x.note?`<div class="note">${esc(x.note)}</div>`:""}<div class="btns"><a href="${u}"><button>İndir</button></a>${acts}</div>`}
const inner=`<div class="meta">${dt(x.t)}</div>${b}`;
return `<div class="card">${selMode?`<div class="sel"><input type="checkbox" ${sel.has(x.id)?"checked":""} onchange="tg('${x.id}')"><div>${inner}</div></div>`:inner}</div>`}).join("")
||`<p class="meta">${all.length?"Bu filtrelerle eşleşen öğe yok.":"Bu odada henüz bir şey yok."}</p>`)}
["q","sortS","dateS","sizeS","d1","d2"].forEach(id=>(["sortS","dateS","sizeS"].includes(id)?["input","change"]:["input"]).forEach(ev=>$("#"+id).addEventListener(ev,()=>{if(id=="dateS")$("#drange").style.display=$("#dateS").value=="custom"?"flex":"none";render(true)})));
window.tg=id=>{sel.has(id)?sel.delete(id):sel.add(id);selUi()};
$("#selb").onclick=()=>{selMode=!selMode;sel.clear();render(true)};
$("#selx").onclick=()=>{selMode=false;sel.clear();render(true)};
$("#selall").onclick=()=>{const a=view();if(a.every(x=>sel.has(x.id)))sel.clear();else a.forEach(x=>sel.add(x.id));render(true)};
$("#seldel").onclick=async()=>{if(!sel.size)return;if(!confirm(`${sel.size} öğe kalıcı olarak silinsin mi?`))return;
const r=await fetch(api("/delete"),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ids:[...sel]})});
if(await bad(r))return;if(!r.ok){$("#st").textContent=await r.text();return}selMode=false;sel.clear();load()};
$("#delroom").onclick=async()=>{if(!confirm(`"${room}" odası ve içindeki HER ŞEY kalıcı olarak silinsin mi?`))return;
const r=await fetch(api(""),{method:"DELETE"});if(await bad(r))return;if(!r.ok){$("#st").textContent=await r.text();return}loadRooms()};
async function load(){try{const r=await fetch(api(""));if(await bad(r))return;if(!r.ok){$("#st").textContent=await r.text();return}
const j=await r.json();all=j.items;if(j.name)$("#rt").textContent=j.name;render();
$("#info").textContent=`Bu oda ${sz(j.used)} · sunucu ${sz(j.total)} / ${sz(j.limit)} · `+(j.ttl?`${Math.round(j.ttl/86400)} gün sonra silinir`:"otomatik silinmez")}catch(e){}}
async function copyText(t){try{await navigator.clipboard.writeText(t);return true}catch(e){}
try{const a=document.createElement("textarea");a.value=t;a.style.cssText="position:fixed;opacity:0";document.body.appendChild(a);a.focus();a.select();const ok=document.execCommand("copy");a.remove();return ok}catch(e){return false}}
window.cp=async(id,btn)=>{const ok=await copyText(all.find(i=>i.id==id).text);const o="Kopyala";btn.textContent=ok?"Kopyalandı ✓":"Kopyalanamadı";setTimeout(()=>{btn.textContent=o},1500)};
let edId="";
window.ren=id=>{const x=all.find(i=>i.id==id);if(!x)return;edId=id;$("#edt").textContent=x.kind=="text"?"Metni, başlığı ve notu düzenle":"Başlık ve not";
$("#edn").value=x.name||"";$("#edn").placeholder=x.kind=="text"?"Başlık (boş bırakırsan kalkar)":"Başlık / ad (uzantı kalır)";$("#edo").value=x.note||"";$("#edtx").style.display=x.kind=="text"?"block":"none";$("#edtx").value=x.text||"";$("#edm").textContent="";$("#ed").style.display="flex";setTimeout(()=>$("#edn").focus(),50)};
$("#edx").onclick=()=>{$("#ed").style.display="none"};
$("#eds").onclick=async()=>{const r=await fetch(api("/"+edId),{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify(Object.assign({name:$("#edn").value,note:$("#edo").value},$("#edtx").style.display!="none"?{text:$("#edtx").value}:{}))});
if(await bad(r)){$("#ed").style.display="none";return}if(!r.ok){$("#edm").textContent=await r.text();return}$("#ed").style.display="none";load()};
window.del=async id=>{if(!confirm("Silinsin mi?"))return;const r=await fetch(api("/"+id),{method:"DELETE"});if(await bad(r))return;if(!r.ok)$("#st").textContent=await r.text();load()};
$("#send").onclick=async()=>{const t=$("#txt").value;if(!t.trim())return;
const r=await fetch(api("/text"),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:t,name:$("#ttl").value})});
if(await bad(r))return;if(!r.ok){$("#st").textContent=await r.text();return}$("#txt").value="";$("#ttl").value="";load()};
$("#paste").onclick=async()=>{$("#txt").value=await navigator.clipboard.readText()};
function up1(f,n,N){return new Promise(res=>{const fd=new FormData();if(N==1&&$("#mtt").value.trim())fd.append("name",$("#mtt").value.trim());if($("#mnt").value.trim())fd.append("note",$("#mnt").value.trim());fd.append("f",f);const x=new XMLHttpRequest();
x.open("POST",api("/file"));$("#bar").style.display="block";
x.upload.onprogress=e=>{if(e.lengthComputable){$("#bi").style.width=(e.loaded/e.total*100)+"%";$("#st").textContent=`Yükleniyor ${n}/${N}: ${f.name} %${Math.round(e.loaded/e.total*100)}`}};
x.onload=()=>{if(x.status==401)showLogin("Oturum bitti, tekrar giriş yap");else if(x.status>=300)$("#st").textContent=x.responseText.slice(0,150);res(x.status<300)};x.onerror=()=>{$("#st").textContent="Bağlantı hatası";res(false)};x.send(fd)})}
async function up(files){files=[...files];let ok=0;for(let i=0;i<files.length;i++)if(await up1(files[i],i+1,files.length))ok++;
$("#bar").style.display="none";$("#bi").style.width="0";if(ok==files.length){$("#st").textContent=`${ok} dosya yüklendi ✓ (başlık/not için "Düzenle")`;$("#mtt").value="";$("#mnt").value=""}load()}
$("#pick").onclick=e=>{e.preventDefault();$("#file").click()};$("#file").onchange=e=>{up(e.target.files);e.target.value=""};
const d=$("#drop");["dragover","dragenter"].forEach(n=>d.addEventListener(n,e=>{e.preventDefault();d.classList.add("on")}));
["dragleave","drop"].forEach(n=>d.addEventListener(n,e=>{e.preventDefault();d.classList.remove("on")}));
d.addEventListener("drop",e=>up(e.dataTransfer.files));
document.addEventListener("paste",e=>{if(room&&e.clipboardData.files.length)up(e.clipboardData.files)});

/* ---- Giriş ---- */
$("#eye").onclick=()=>{const p=$("#pw");const h=p.type=="password";p.type=h?"text":"password";$("#eye").textContent=h?"Gizle":"Göster"};
async function doLogin(){const r=await fetch("/auth/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({pass:$("#pw").value})});
if(r.ok){$("#pw").value="";$("#lgst").textContent="";boot()}else $("#lgst").textContent=await r.text()}
$("#lg").onclick=doLogin;$("#pw").onkeydown=e=>{if(e.key=="Enter")doLogin()};
$("#out").onclick=async e=>{e.preventDefault();await fetch("/auth/logout",{method:"POST"});showLogin("Çıkış yapıldı")};
async function boot(){let ok=false;try{ok=(await (await fetch("/auth/me")).json()).ok}catch(e){}
if(!ok){showLogin();return}showApp();
const h=location.hash.length>1?decodeURIComponent(location.hash.slice(1)):"";
if(h)openRoom(h);else loadRooms()}
boot()
</script></body></html>"""


@app.get("/")
def index():
    return Response(PAGE, mimetype="text/html")


if __name__ == "__main__":
    app.run("127.0.0.1", int(os.environ.get("PORT", 8004)))
