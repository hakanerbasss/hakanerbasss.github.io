#!/usr/bin/env python3
"""Transfer (KodBox) - kodla anlik metin/foto/ses/video/dosya transferi + gecmis.
Bagimsiz servis: kendi venv'i, kendi portu (8004), veri deposu repo DISINDA (~/kodbox-data).
TEK giris sifresi (KODBOX_PASS) ister; dogru girilince 30 gunluk cerez verilir, sonra kodla kutu acilir.
Disk dolmasin diye: sure dolanlar silinir (saatlik + her yuklemede), toplam sinir asilirsa EN ESKILER
silinir, bos disk azsa yukleme reddedilir.
Ortam: KODBOX_PASS (zorunlu), KODBOX_DATA, KODBOX_TTL (sn, 0=hic silme, vars. 7 gun),
       KODBOX_MAX_MB (tek dosya), KODBOX_ROOM_MB (kod basina), KODBOX_TOTAL_MB (sunucu toplam, vars. 5000),
       KODBOX_MIN_FREE_MB (diskte birakilacak bos alan, vars. 1500)
"""
import os, re, json, time, uuid, hashlib, mimetypes, hmac, shutil, threading
from collections import defaultdict, deque
from flask import Flask, request, jsonify, send_file, abort, Response
from werkzeug.utils import secure_filename
from werkzeug.exceptions import HTTPException

DATA = os.environ.get("KODBOX_DATA", os.path.expanduser("~/kodbox-data"))
PASS = os.environ.get("KODBOX_PASS", "")
TOTAL_MB = int(os.environ.get("KODBOX_TOTAL_MB", 5000))
MIN_FREE_MB = int(os.environ.get("KODBOX_MIN_FREE_MB", 1500))
SESSION_DAYS = 30
TTL = int(os.environ.get("KODBOX_TTL", 7 * 24 * 3600))
MAX_MB = int(os.environ.get("KODBOX_MAX_MB", 500))
ROOM_MB = int(os.environ.get("KODBOX_ROOM_MB", 2000))
CODE_RE = re.compile(r"^[a-z0-9_-]{4,40}$")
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
    if request.path.startswith("/api/"):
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


def room(code):
    code = (code or "").strip().lower()
    if not CODE_RE.match(code):
        abort(400, "Kod 4-40 karakter: harf, rakam, - veya _")
    ip = client_ip()
    q, now = hits[ip], time.time()
    q.append(now)
    if len(q) == q.maxlen and now - q[0] < 60:
        abort(429, "Cok fazla istek")
    d = os.path.join(DATA, hashlib.sha256(code.encode()).hexdigest()[:32])
    os.makedirs(d, exist_ok=True)
    return d


def cleanup(d):
    if not TTL:
        return
    now = time.time()
    for f in os.listdir(d):
        p = os.path.join(d, f)
        if now - os.path.getmtime(p) > TTL:
            try: os.remove(p)
            except OSError: pass


def items(d):
    cleanup(d)
    out = []
    for f in os.listdir(d):
        if f.endswith(".json"):
            try:
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    out.append(json.load(fh))
            except Exception:
                pass
    return sorted(out, key=lambda m: m["t"], reverse=True)


def used_bytes(d):
    return sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d) if f.endswith(".bin"))


def purge_all(incoming=0):
    """Suresi dolanlari sil; (gelen dosya dahil) toplam sinir asilirsa en eskileri sil; bos klasorleri kaldir."""
    entries = []
    for r in os.listdir(DATA):
        d = os.path.join(DATA, r)
        if not os.path.isdir(d):
            continue
        cleanup(d)
        for f in os.listdir(d):
            if f.endswith(".json"):
                try: entries.append((os.path.getmtime(os.path.join(d, f)), d, f[:-5]))
                except OSError: pass
        if not os.listdir(d):
            try: os.rmdir(d)
            except OSError: pass
    total, limit = total_bytes(), TOTAL_MB * 1024 * 1024
    if total + incoming > limit:
        for _, d, i in sorted(entries):
            for ext in (".bin", ".json"):
                p = os.path.join(d, i + ext)
                try:
                    n = os.path.getsize(p)
                    os.remove(p)
                    if ext == ".bin": total -= n
                except OSError:
                    pass
            if total + incoming <= limit * 0.9:
                break


def _janitor():
    while True:
        try: purge_all()
        except Exception: pass
        time.sleep(3600)


if not os.environ.get("KODBOX_NO_JANITOR"):
    threading.Thread(target=_janitor, daemon=True).start()


@app.after_request
def hdr(r):
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Cache-Control"] = "no-store"
    return r


@app.get("/api/<code>")
def lst(code):
    d = room(code)
    return jsonify(items=items(d), used=used_bytes(d), quota=ROOM_MB * 1024 * 1024, ttl=TTL)


@app.post("/api/<code>/text")
def add_text(code):
    d = room(code)
    text = (request.get_json(silent=True) or {}).get("text", "")
    if not text.strip() or len(text) > 200_000:
        abort(400, "Bos veya cok uzun metin")
    i = uuid.uuid4().hex[:12]
    with open(os.path.join(d, i + ".json"), "w", encoding="utf-8") as fh:
        json.dump({"id": i, "kind": "text", "text": text, "t": time.time()}, fh)
    return jsonify(ok=True)


@app.post("/api/<code>/file")
def add_file(code):
    d = room(code)
    n = request.content_length or 0
    if n > TOTAL_MB * 1024 * 1024:
        abort(413, "Dosya sunucunun toplam sinirindan buyuk")
    purge_all(n)                                  # sure dolanlari sil, gerekirse en eskileri sil
    if shutil.disk_usage(DATA).free - n < MIN_FREE_MB * 1024 * 1024:
        abort(Response("Sunucuda yeterli bos disk yok", status=507, mimetype="text/plain"))
    os.makedirs(d, exist_ok=True)
    for f in request.files.getlist("f"):
        if used_bytes(d) + (request.content_length or 0) > ROOM_MB * 1024 * 1024:
            abort(413, "Bu kodun alani dolu, eski dosyalari sil")
        name = secure_filename(f.filename or "") or "dosya"
        mime = f.mimetype if f.mimetype and f.mimetype != "application/octet-stream" \
            else (mimetypes.guess_type(name)[0] or "application/octet-stream")
        i = uuid.uuid4().hex[:12]
        path = os.path.join(d, i + ".bin")
        f.save(path)
        with open(os.path.join(d, i + ".json"), "w", encoding="utf-8") as fh:
            json.dump({"id": i, "kind": "file", "name": name, "mime": mime,
                       "size": os.path.getsize(path), "t": time.time()}, fh)
    return jsonify(ok=True)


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
main{max-width:720px;margin:0 auto;padding:14px}h1{font-size:20px;margin:6px 0 12px}
input,textarea,button{font:inherit;border-radius:10px;border:1px solid #334155;background:#1e293b;color:inherit;padding:11px;width:100%}
button{background:#2563eb;border:0;cursor:pointer;font-weight:600}button.g{background:#334155}button.r{background:#7f1d1d}
.row{display:flex;gap:8px;margin:8px 0}.row>*{flex:1}.row>button{flex:0 0 auto;width:auto;padding:11px 16px}
.card{background:#1e293b;border-radius:12px;padding:12px;margin:8px 0;word-break:break-word}
.card pre{white-space:pre-wrap;margin:0 0 8px;font:inherit}.meta{font-size:12px;color:#94a3b8}
.drop{border:2px dashed #475569;border-radius:12px;padding:16px;text-align:center;color:#94a3b8;margin:8px 0}
.drop.on{border-color:#2563eb;color:#e2e8f0}small{color:#94a3b8}a{color:#60a5fa;text-decoration:none}
img.pv,video.pv{width:100%;max-height:60vh;object-fit:contain;border-radius:8px;background:#000;margin:6px 0}audio{width:100%;margin:6px 0}
.tabs{display:flex;gap:6px;overflow-x:auto;margin:10px 0}.tabs button{width:auto;flex:0 0 auto;padding:7px 12px;background:#334155;font-size:13px}.tabs button.on{background:#2563eb}
.bar{height:6px;background:#334155;border-radius:3px;overflow:hidden;margin:6px 0;display:none}.bar i{display:block;height:100%;background:#22c55e;width:0}
.btns{display:flex;gap:6px}.btns>*{flex:1}.btns a button{width:100%}
</style></head><body><main>
<h1>📦 Transfer</h1><p style="margin:-6px 0 10px"><a href="https://hakanerbasss.github.io/cv/">← CV</a></p>
<div id="login" style="display:none">
<small>1) Giriş şifresini yaz. Bu cihazda 30 gün hatırlanır.</small>
<div class="row"><input id="pw" type="password" placeholder="Giriş şifresi" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false">
<button class="g" id="eye" type="button">Göster</button></div>
<div class="row"><button id="lg" type="button">Giriş</button></div>
<div id="lgst" class="meta"></div></div>
<div id="app" style="display:none">
<small>2) Bir kod yaz. Aynı kodu giren (şifreyi bilen) kişi aynı kutuyu görür. Uzun kod daha güvenli.</small>
<div class="row"><input id="code" placeholder="Kod (ör. hknerbs-482)" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false">
<button id="go">Gir</button></div>
<div class="meta" style="text-align:right"><a href="#" id="out">Çıkış</a></div>
<div id="box" style="display:none">
<textarea id="txt" rows="2" placeholder="Metin / link yaz…"></textarea>
<div class="row"><button id="send">Metni gönder</button><button class="g" id="paste">Yapıştır</button></div>
<div class="drop" id="drop">Dosyaları bırak veya <a href="#" id="pick">seç</a> (foto, ses, video, her şey)<input type="file" id="file" multiple hidden></div>
<div class="bar" id="bar"><i id="bi"></i></div><div id="st" class="meta"></div>
<div class="tabs" id="tabs"></div><div id="list"></div><div id="info" class="meta"></div></div>
</div>
</main><script>
const $=s=>document.querySelector(s);let code="",timer,all=[],filter="all",sig="";
const esc=s=>s.replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const api=p=>"/api/"+encodeURIComponent(code)+p;
function showLogin(msg){clearInterval(timer);$("#app").style.display="none";$("#login").style.display="block";if(msg)$("#lgst").textContent=msg}
function showApp(){$("#login").style.display="none";$("#app").style.display="block"}
async function bad(r){if(r.status==401){showLogin("Oturum bitti, tekrar giriş yap");return true}return false}
const sz=n=>n>1e9?(n/1e9).toFixed(2)+" GB":n>1e6?(n/1e6).toFixed(1)+" MB":Math.ceil(n/1e3)+" KB";
const dt=t=>new Date(t*1000).toLocaleString("tr-TR",{day:"2-digit",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit"});
const type=x=>x.kind=="text"?"text":x.mime.startsWith("image/")?"img":x.mime.startsWith("video/")?"video":x.mime.startsWith("audio/")?"audio":"file";
const TABS=[["all","Hepsi"],["text","Metin"],["img","Foto"],["audio","Ses"],["video","Video"],["file","Dosya"]];
function tabs(){$("#tabs").innerHTML=TABS.map(([k,v])=>`<button class="${k==filter?"on":""}" onclick="filter='${k}';render(true)">${v}</button>`).join("")}
function render(force){const a=all.filter(x=>filter=="all"||type(x)==filter);const s=filter+a.map(x=>x.id).join();
if(!force&&s==sig)return;sig=s;tabs();
$("#list").innerHTML=a.map(x=>{const t=type(x),u=api("/"+x.id);let b;
if(t=="text")b=`<pre>${esc(x.text)}</pre><div class="btns"><button class="g" onclick="cp('${x.id}')">Kopyala</button><button class="r" onclick="del('${x.id}')">Sil</button></div>`;
else{const pv=t=="img"?`<a href="${u}?inline=1" target="_blank"><img class="pv" loading="lazy" src="${u}?inline=1"></a>`
:t=="video"?`<video class="pv" controls preload="metadata" src="${u}?inline=1"></video>`
:t=="audio"?`<audio controls preload="none" src="${u}?inline=1"></audio>`:"";
b=`<b>${esc(x.name)}</b> <span class="meta">${sz(x.size)}</span>${pv}<div class="btns"><a href="${u}"><button>İndir</button></a><button class="r" onclick="del('${x.id}')">Sil</button></div>`}
return `<div class="card"><div class="meta">${dt(x.t)}</div>${b}</div>`}).join("")||'<p class="meta">Burada henüz bir şey yok.</p>'}
async function load(){try{const r=await fetch(api(""));if(await bad(r))return;if(!r.ok){$("#st").textContent=await r.text();return}
const j=await r.json();all=j.items;render();
$("#info").textContent=`${all.length} öğe · ${sz(j.used)} / ${sz(j.quota)} kullanıldı · `+(j.ttl?`${Math.round(j.ttl/86400)} gün sonra silinir`:"süresiz saklanır")}catch(e){}}
window.cp=id=>navigator.clipboard.writeText(all.find(i=>i.id==id).text);
window.del=async id=>{if(!confirm("Silinsin mi?"))return;const r=await fetch(api("/"+id),{method:"DELETE"});if(await bad(r))return;if(!r.ok)$("#st").textContent=await r.text();load()};
function enter(c){code=c.trim().toLowerCase();if(!code)return;location.hash=code;$("#box").style.display="block";sig="";load();clearInterval(timer);timer=setInterval(load,3000)}
$("#go").onclick=()=>enter($("#code").value);$("#code").onkeydown=e=>e.key=="Enter"&&enter(e.target.value);
$("#send").onclick=async()=>{const t=$("#txt").value;if(!t.trim())return;
const r=await fetch(api("/text"),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:t})});
if(await bad(r))return;if(!r.ok){$("#st").textContent=await r.text();return}$("#txt").value="";load()};
$("#paste").onclick=async()=>{$("#txt").value=await navigator.clipboard.readText()};
function up1(f,n,N){return new Promise(res=>{const fd=new FormData();fd.append("f",f);const x=new XMLHttpRequest();
x.open("POST",api("/file"));$("#bar").style.display="block";
x.upload.onprogress=e=>{if(e.lengthComputable){$("#bi").style.width=(e.loaded/e.total*100)+"%";$("#st").textContent=`Yükleniyor ${n}/${N}: ${f.name} %${Math.round(e.loaded/e.total*100)}`}};
x.onload=()=>{if(x.status==401)showLogin("Oturum bitti, tekrar giriş yap");else if(x.status>=300)$("#st").textContent=x.responseText.slice(0,150);res(x.status<300)};x.onerror=()=>{$("#st").textContent="Bağlantı hatası";res(false)};x.send(fd)})}
async function up(files){files=[...files];let ok=0;for(let i=0;i<files.length;i++)if(await up1(files[i],i+1,files.length))ok++;
$("#bar").style.display="none";$("#bi").style.width="0";if(ok==files.length)$("#st").textContent=`${ok} dosya yüklendi ✓`;load()}
$("#pick").onclick=e=>{e.preventDefault();$("#file").click()};$("#file").onchange=e=>{up(e.target.files);e.target.value=""};
const d=$("#drop");["dragover","dragenter"].forEach(n=>d.addEventListener(n,e=>{e.preventDefault();d.classList.add("on")}));
["dragleave","drop"].forEach(n=>d.addEventListener(n,e=>{e.preventDefault();d.classList.remove("on")}));
d.addEventListener("drop",e=>up(e.dataTransfer.files));
document.addEventListener("paste",e=>{if(code&&e.clipboardData.files.length)up(e.clipboardData.files)});
$("#eye").onclick=()=>{const p=$("#pw");const h=p.type=="password";p.type=h?"text":"password";$("#eye").textContent=h?"Gizle":"Göster"};
async function doLogin(){const r=await fetch("/auth/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({pass:$("#pw").value})});
if(r.ok){$("#pw").value="";$("#lgst").textContent="";boot()}else $("#lgst").textContent=await r.text()}
$("#lg").onclick=doLogin;$("#pw").onkeydown=e=>{if(e.key=="Enter")doLogin()};
$("#out").onclick=async e=>{e.preventDefault();await fetch("/auth/logout",{method:"POST"});showLogin("Çıkış yapıldı")};
async function boot(){let ok=false;try{ok=(await (await fetch("/auth/me")).json()).ok}catch(e){}
if(!ok){showLogin();return}showApp();
if(location.hash.length>1){$("#code").value=decodeURIComponent(location.hash.slice(1));enter($("#code").value)}}
boot()
</script></body></html>"""


@app.get("/")
def index():
    return Response(PAGE, mimetype="text/html")


if __name__ == "__main__":
    app.run("127.0.0.1", int(os.environ.get("PORT", 8004)))
