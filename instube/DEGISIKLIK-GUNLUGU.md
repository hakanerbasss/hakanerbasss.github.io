# InsTube — Değişiklik Günlüğü

**Bu dosya "kim en son ne yaptı?" sorusunun tek cevabıdır.** En üstteki kayıt
her zaman en yenisidir. Kod okuyup tahmin etme — önce buraya bak.

## Her oturumun uyacağı 3 kural

1. **Başlarken:** `git fetch origin main && git reset --hard origin/main`
   (Oturum açılırken bu otomatik kontrol ediliyor — uyarı çıkarsa görmezden gelme.)
2. **İş biterken:** aşağıya **en üste** bir kayıt ekle, sonra commit et.
3. **Commit'i main'e al ve dalı sil.** main'e girmeyen iş yok sayılır;
   sunucu (`git pull`) sadece main'i çeker.

Kayıt şablonu — kopyala, doldur, **en üste** yapıştır:

```
### 30.11.2026 — cv/: "Son güncelleme" tarihi (otomatik)
**Dal:** main · **Durum:** statik + Actions

- `cv/index.html`: web üstünde "İş arıyorum · Son güncelleme" satırı, PDF 2. sayfa başlığında güncelleme tarihi (`<span class="gd">`).
- `.github/workflows/cv-pdf.yml`: her cv/index.html push'unda tarih (Europe/Istanbul) otomatik yazılır; bot index.html'i de commit eder (bot push'u iş akışını tekrar tetiklemez).

### 29.11.2026 — cv/: Ödüller kartı, proje listesi sadeleştirildi
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: bitirme tezi Lisans satırından kaldırıldı; web'de ayrı "Ödüller" kartı, PDF 2. sayfada "Ödüller" kutusu; projeler: TİS Asistanı, Baretim Mavi, WhatsApp API.

### 29.11.2026 — cv/: 2. sayfaya "Ödül" kutusu
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: 2. sayfa üstüne 2014 Tüyap Biyomedikal Mühendisleri Yarışması birinciliği kutusu.

### 29.11.2026 — cv/: bitirme tezi ve 2014 Tüyap yarışma birinciliği
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: Lisans satırlarına bitirme tezi (yürüyüş analizi cihazı, düz taban/basınç noktaları, ortopedik ayakkabı) ve 2014 Tüyap Biyomedikal Mühendisleri Yarışması 1.'lik ödülü.

### 29.11.2026 — cv/: "Tam burslu" vurgusu öne alındı
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: TED Koleji satırlarında "Tam burslu (bursluluk sınavı)" kalın ve önde (özel okul = paralı sanılmasın).

### 29.11.2026 — cv/: TED Koleji tam burslu + İngilizce ağırlıklı
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: TED Karabük Koleji satırlarına "tam burslu (bursluluk sınavı)" ve "İngilizce ağırlıklı eğitim".

### 29.11.2026 — cv/: telefonda yazdırınca arka plan renkleri basılsın
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: baskıda `print-color-adjust: exact` (lacivert yan şerit telefon yazdırmada beyaz çıkıp açık renkli yazılar okunmuyordu).

### 29.11.2026 — cv/: telefonda yazdırma küçük çıkıyordu
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: ekran sığdırma zoom'u (fit) baskıda sıfırlandı (print CSS + beforeprint/afterprint).

### 29.11.2026 — cv/: üç nokta (⋮) araç menüsü
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: Paylaş/Yazdır butonları yerine ⋮ menüsü: linki paylaş, PDF'i paylaş (cihaz destekliyorsa dosya olarak), linki kopyala, PDF indir, yazdır.

### 29.11.2026 — cv/: Yazdır butonu
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: menüye "Yazdır" butonu (window.print, A4 2 sayfa baskı stili).

### 29.11.2026 — cv/: Paylaş butonu
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: menüye "Paylaş" butonu (telefonda paylaşım menüsü, masaüstünde linki kopyalar).

### 29.11.2026 — cv/: ikinci telefon hattı eklendi
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: İletişim listesine ikinci telefon numarası.

### 29.11.2026 — cv/: açık adres eklendi
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: İletişim listesinde "Avcılar / İstanbul" yerine açık mahalle/sokak adresi.

### 29.11.2026 — cv/: yapay zekâ kartı sayfanın en altına taşındı
**Dal:** main · **Durum:** statik dosya

- `cv/index.html`: web görünümünde "Yapay Zekâ ile Çalışma" kartı Eğitim kartının altından alınıp CV sayfalarının altına konuldu (PDF'te zaten 2. sayfada).

### 29.11.2026 — cv/: belediye görev adları TİS'e göre, giriş/çıkış tarihi
**Dal:** main · **Durum:** statik dosya (PDF Actions ile yenilenir)

- `cv/index.html`: belediye kutusu başlığı TİS görev adlarıyla (Temizlik Elemanı / Süpürgeci / Araç Arkası İşçisi), işveren Bathonea Yapı A.Ş., giriş 22.05.2026 – çıkış 15.11.2026, dört görev maddesi.

### 29.11.2026 — cv/: belediye deneyimi vurgulandı
**Dal:** main · **Durum:** statik dosya (PDF Actions ile yenilenir)

- `cv/index.html`: Avcılar Belediyesi deneyimi renkli kutu + maddelerle öne çıkarıldı.

### 29.11.2026 — cv/: iletişim bölümüne site adresi eklendi
**Dal:** main · **Durum:** yalnızca statik dosya (PDF Actions ile yenilenir)

- `cv/index.html`: yan şerit İletişim listesine `hakanerbasss.github.io/cv` bağlantısı.

### 27.11.2026 — TİS Asistanı vitrin sayfası: daha güçlü giriş, telefon çerçeveli galeri, "nasıl çalışır" ve teknik detaylar
**Dal:** main · **Durum:** yalnızca statik dosya

- `uygulamalarim/tis-asistani.html`: net değer cümlesi ve telefon çerçeveli büyük görselle güçlendirilmiş giriş; ekran görüntüleri artık gerçek telefon çerçevesinde, tıklayınca büyüyor (native `<dialog>`, dışarı tıklayınca kapanır); "Nasıl çalışır?" (3 adım) ve "Kimler için?" eklendi; "Arkasındaki mühendislik" bölümüne doğrulanmış teknoloji bilgisi (Flask/SQLite/Jinja/vanilla JS, PWA, Android TWA, GitHub Actions ile otomatik APK derleme) eklendi.
- `tis-asistani/menu.jpg`: sağ kenarda donuk arka planda görünen bir bordro tutarı fark edildi, görsel menü paneliyle sınırlı kalacak şekilde yeniden kırpıldı (gizlilik).

### 27.11.2026 — PDF: Eğitim 1. sayfanın üstüne, Yapay Zekâ bölümü 2. sayfaya eklendi
**Dal:** main · **Durum:** PDF yine 2 sayfa (Actions otomatik üretir)

- `cv/index.html`: yazdırmaya özel (.po) Eğitim ve Yapay Zekâ blokları; web görünümünde bunlar gizli (web'de üstteki kartlar var). 2. sayfadaki alttaki Eğitim bölümü yazdırmada gizlendi.

### 27.11.2026 — uygulamalarim/: TİS Asistanı ve WhatsApp API detay sayfaları
**Dal:** main · **Durum:** yalnızca statik dosya

- `uygulamalarim/tis-asistani.html` (+ `tis-asistani/*.jpg` ekran görüntüleri, maaş/bordro tutarları kırpıldı), `uygulamalarim/whatsapp-api.html` (kaynak koddan derlenen özellikler), `uygulamalarim/index.html` kartlarına "Detaylı incele" bağlantıları.

### 27.11.2026 — cv/ ve uygulamalarim/ PWA yapıldı (ana ekrana eklenebilir)
**Dal:** main · **Durum:** yalnızca statik dosya

- `cv/manifest.json`, `cv/sw.js` (ağ öncelikli, CACHE sürüm artırmaya gerek yok), `cv/pwa.js`, `cv/icons/`: PWA dosyaları; menüye "Ana ekrana ekle" butonu eklendi, ilk açılışta bir kez hatırlatır. Kapsam "/", başlangıç /cv/.

### 27.11.2026 — cv/index.html değişince PDF otomatik yenilenir (GitHub Actions)
**Dal:** main · **Durum:** Actions çalışması izlenmeli

- `.github/workflows/cv-pdf.yml`: yalnızca `cv/index.html` ve `cv/foto.jpg` değişince çalışır, `cv/Hakan-Erbas-CV.pdf` dosyasını yeniden üretip main'e commit eder. Sunucu akışına dokunmaz.

### 27.11.2026 — cv/: YouTube yazısı @hakanerbasss, "Yapay Zekâ ile Çalışma" kartı, PDF yenilendi
**Dal:** main · **Durum:** yalnızca statik dosya

- `cv/index.html`, `cv/Hakan-Erbas-CV.pdf`: kart yalnızca web sayfasında (PDF çıktısında gizli).

### 27.11.2026 — menüdeki YouTube butonu kanala (@hakanerbasss) bağlandı
**Dal:** main · **Durum:** yalnızca statik dosya

- `cv/index.html`, `uygulamalarim/index.html`: YouTube bağlantısı arama yerine kanal adresi.

### 27.11.2026 — cv/ ve uygulamalarim/: menü ve kartın telefonda tam genişlik olması için düzeltme
**Dal:** main · **Durum:** yalnızca statik dosya

- `cv/index.html`, `uygulamalarim/index.html`: taşan içerik yüzünden menü yarım kalıyordu; içerik overflow:hidden sarmalayıcıya alındı.

### 27.11.2026 — cv/ sayfasının en üstüne Eğitim kartı eklendi
**Dal:** main · **Durum:** yalnızca statik dosya

- `cv/index.html`: menünün altında Eğitim özeti kartı (yazdırma/PDF çıktısında gizli).

### 27.11.2026 — cv/ ve uygulamalarim/ sayfalarına üst menü ve PDF indir butonu eklendi
**Dal:** main · **Durum:** yalnızca statik dosya

- `cv/index.html`, `uygulamalarim/index.html`: ortak üst menü (CV, Uygulamalarım, GitHub, YouTube, PDF indir); CV sayfası telefonda ekrana sığacak şekilde ölçekleniyor.

### 27.11.2026 — uygulamalarim/ sayfası eklendi (Play linkleri + TİS Asistanı web butonu)
**Dal:** main · **Durum:** yalnızca statik dosya

- `uygulamalarim/index.html`: kartlar, Google Play ve tis.wizaicorp.com butonları. Başka klasöre dokunulmadı.

### 27.11.2026 — cv/ klasörü eklendi (Hakan Erbaş CV, statik sayfa + PDF)
**Dal:** main · **Durum:** yalnızca statik dosya, sunucuya etkisi yok

- `cv/index.html`, `cv/foto.jpg`, `cv/Hakan-Erbas-CV.pdf`: GitHub Pages üzerinde yayınlanır. Başka klasöre dokunulmadı.

### GG.AA.YYYY — <tek cümlelik özet>
**Commit:** `<hash>` · **Dal:** `<dal adı veya main>` · **Durum:** sunucuda test edildi / edilmedi

- Ne değişti (dosya adıyla): ...
- Neden: ...
- Dikkat: bir sonraki oturumun bilmesi gereken şey (yarım kalan iş, riskli yer)
```

---

## Kayıtlar

### 02.12.2026 — cv/: iç adresler cv.wizaicorp.com oldu
**Dal:** main · **Durum:** statik + Actions (PDF otomatik yenilenir)

- `cv/index.html`: PDF başlığındaki görünen adres ve paylaşma bağlantısı (`var U`) `https://cv.wizaicorp.com/` yapıldı. Eski github.io/cv adresi de çalışmaya devam eder.

### 02.12.2026 — cv.wizaicorp.com yayında, Transfer "← CV" bağlantısı güncellendi
**Dal:** main · **Durum:** Worker Cloudflare'de kurulu ve çalışıyor

- `transfer/app.py`: "← CV" bağlantısı `https://cv.wizaicorp.com/` adresine çevrildi (sunucuda `git pull` + `setup.sh` ile yayına girer).

### 02.12.2026 — cv.wizaicorp.com: sunucudan bağımsız Cloudflare Worker
**Dal:** main · **Durum:** dosya hazır, Cloudflare panelinde kurulum bekliyor

- `deploy/cloudflare/cv-worker.js` + `README.md`: cv.wizaicorp.com → hakanerbasss.github.io ters vekil (adres çubuğu cv.wizaicorp.com kalır). Sunucuya bağlı değil.
- GitHub Pages'e özel alan adı BAĞLANMADI (app-ads.txt / gizlilik sayfası adresleri bozulmasın).
- `sitebot/config.py`: `RESERVED_SUBDOMAINS`'a `cv` eklendi.

### 02.12.2026 — transfer/: metin notları (başlık + kopyalanacak metin) cilası
**Commit:** `bu commit` · **Dal:** `main` · **Durum:** sunucuda güncelleme bekliyor (git pull + setup.sh)

- Besteci etiketleri netleşti: "Başlık (ör. Fingerprint kodu)", "Kopyalanacak metin / kod / link…", buton "Notu kaydet".
- Kopyala düğmesi geri bildirim veriyor ("Kopyalandı ✓", 1,5 sn) ve pano reddederse `execCommand` yedeği var. Panoya SADECE metin gider (başlık değil).
- Tek satırlık kısa metin (≤200 karakter) monospace gösterilir (kod/parmak izi okunaklı).
- "Düzenle" penceresi metin öğelerinde metnin kendisini de düzenletir (`PATCH` `{text}`; boş/200k üstü 400; dosyalarda yok sayılır).
- Test: gerçek Chrome'da (pano okuma dahil) + backend.

### 02.12.2026 — transfer/: başlık + not, arama, filtre, sıralama
**Commit:** `bu commit` · **Dal:** `main` · **Durum:** sunucuda güncelleme bekliyor (git pull + setup.sh)

- Öğeye başlık (`name`) ve not (`note`, altında görünür, en fazla 1000 karakter). Yüklerken (`<details>`: başlık tek dosya için, not tüm dosyalara) veya sonradan "Düzenle" penceresi (`PATCH /api/<oda>/<id>` `{name?, note?}`; dosya adında uzantı korunur, boş ad 400).
- Dosya adı artık Türkçe karakteri koruyor (`secure_filename` yerine `safe_name`; eskiden `ş→s`).
- Oda içi: arama (ad/not/metin/mime), sıralama (tarih, ad, boyut), tarih (bugün/7/30/yıl/özel aralık) ve boyut filtresi, tür sekmeleri, "Filtreleri temizle"; hepsi istemci tarafında. Oda listesi: oda adı arama + sıralama + `GET /meta/search?q=` ile tüm odaların içinde arama (sonuca tıklayınca oda açılır, arama kutusu dolu).
- Arama aksan ve büyük/küçük harf duyarsız (`fold`: I/İ/ı→i, NFD).
- **HATA DÜZELTİLDİ:** arama kutusu odaktayken bir düğmeye/bağlantıya dokununca ilk dokunuş kayboluyordu (input `blur`→`change`→liste yeniden çizilir→hedef eleman yok olur→click düşer). Çözüm: metin kutularında `change` yok; `setHtml()` içerik aynıysa DOM'u yeniden kurmuyor (video/ses de kesilmiyor).
- Test: backend + gerçek Chrome'da uçtan uca (yükle+not, düzenle, arama, filtre, sıralama, oda dışı arama).

### 02.12.2026 — transfer/: kalıcı adlı odalar (otomatik silme KALDIRILDI)
**Commit:** `bu commit` · **Dal:** `main` · **Durum:** sunucuda güncelleme bekliyor (git pull + setup.sh)

- Kullanıcı kararı: odalar önemli şeyleri saklamak için (ehliyet resmi, şifreler vb.) → otomatik silme YOK. Bir önceki kayıttaki "7 gün TTL + en eskileri sil" kaldırıldı; `KODBOX_TTL` varsayılan 0, eviction yok.
- Disk koruması artık silmeden: toplam sınır (5 GB) veya boş disk < 1,5 GB ise yeni yükleme reddedilir (507).
- Girişten sonra "Odalarım" ekranı: oda aç/gir, oda adı Türkçe karakterli olabilir (Şifreler); `I/İ/ı/i` aynı sayılır. Odayı komple sil, "Seç" ile çoklu seçip sil, tek tek sil.
- Yeni uçlar: `GET/POST /meta/rooms` (liste/oluştur), `DELETE /api/<oda>` (oda sil), `POST /api/<oda>/delete` (çoklu sil). Olmayan odaya GET artık klasör oluşturmaz.
- Test: backend + gerçek Chrome'da uçtan uca (giriş, oda, metin+resim, seçip silme, oda silme).
- Dikkat: tüm odalar tek global şifreyle açılıyor; oda başına ayrı kilit YOK. Hassas veri (ehliyet, şifreler) için şifre uzun olmalı.

### 02.12.2026 — transfer/: tek giriş şifresi + otomatik temizlik (disk dolmasın)
**Commit:** `bu commit` · **Dal:** `main` · **Durum:** sunucuda güncelleme bekliyor (git pull + setup.sh)

- Önceki tasarımda "kod" ve "yükleme parolası" iki ayrı alandı, karışıklık yarattı. Artık TEK şifre: önce giriş ekranı, doğru şifrede 30 günlük HttpOnly çerez, sonra kod alanı. Tüm `/api/*` çerez ister (indirme/önizleme de). 5 hatalı denemede IP 15 dk kilitlenir. Şifre değişince eski oturumlar geçersiz olur.
- Hatalar düz metin döner (eskiden ham HTML 401 sayfası görünüyordu).
- Disk: TTL 30 gün → 7 gün; her kutuda değil TÜM kutularda saatlik temizlik (eski kod sadece açılan kutuyu temizliyordu); toplam 5 GB aşılırsa en eskiler silinir; boş disk < 1,5 GB ise yükleme reddedilir. 507 hatası düzeltildi (werkzeug'da 507 yoktu, 500 veriyordu).
- `transfer/setup.sh`: certbot'un HTTPS ayarı olan nginx dosyasını artık EZMİYOR (eskiden her çalışmada https düşerdi).
- Şifre repoda YOK; sunucuda `/root/kodbox.env` içinde.

### 02.12.2026 — transfer/: sunucuya kuruldu, CV'ye "Transfer" sekmesi eklendi
**Commit:** `bu commit` · **Dal:** `main` · **Durum:** yayında — https://transfer.wizaicorp.com/

- Kurulum `31.77.69.130` (Bathonea sunucusu) üzerinde `bash transfer/setup.sh` ile elle yapıldı, HTTPS certbot ile alındı. Bathonea (5001) etkilenmedi.
- `cv/index.html`: üst menüye "Transfer" sekmesi (transfer.wizaicorp.com'a gider).
- Hâlâ elle: `transfer-deploy.yml` otomatik tetiklenmiyor (workflow_dispatch). Bu repodaki `SSH_*` secret'ları eski sunucuya bakıyor olabilir; otomatik deploy için yeni sunucunun SSH secret'ları ayrıca tanımlanmalı. Güncelleme: sunucuda `cd ~/hakanerbasss.github.io && git pull && bash transfer/setup.sh`.

### 02.12.2026 — transfer/: kodla dosya/metin transferi (yeni, bağımsız servis)
**Commit:** `bu commit` · **Dal:** `main` · **Durum:** yeni servis, port 8004 — sunucuya kurulum bekliyor

- `transfer/app.py` (Flask): kod yaz → metin/foto/ses/video/dosya yükle, aynı kodu giren görür/indirir; geçmiş, tarih, önizleme. Yükleme/silme için parola (`KODBOX_PASS`), görme/indirme sadece kodla.
- Diğer projelerden bağımsız: kendi venv'i (`transfer/.venv`), `deploy/systemd/transfer.service`, `deploy/nginx/transfer.conf`, kurulum `transfer/setup.sh` (tekrar çalıştırılabilir; nginx testi geçmezse geri alır; başka servise dokunmaz).
- Veri ve parola repo DIŞINDA: `/root/kodbox-data`, `/root/kodbox.env` (git reset --hard silmez).
- `.github/workflows/transfer-deploy.yml`: şimdilik SADECE elle tetiklenir (hedef sunucu netleşmedi; push'ta yanlış sunucuya kurulmasın).
- `sitebot/config.py`: `transfer` ayrılmış subdomain listesine eklendi.
- CV'deki "Transfer" sekmesi BİLEREK eklenmedi: servis yayında olmadan CV'de ölü link görünmesin. Servis çalışınca `cv/index.html` nav'ına `<a href="https://transfer.wizaicorp.com/">Transfer</a>` eklenecek.
- Dikkat: DNS'te `transfer.wizaicorp.com` A kaydı sunucuya yönlendirilmeli, ilk kurulumda `SSL=1` ile certbot çalıştırılmalı.

### 22.08.2026 — Sıfırdan sunucu kurulumu (deploy/) — InsTube artık kendi venv'inde
**Commit:** `bu commit` · **Dal:** `main` · **Durum:** sunucuda ÇALIŞTIRILMADI (yeni sunucu için hazırlandı)

- Yeni: `deploy/bootstrap.sh` — boş bir Ubuntu'yu tek komutla çalışır hâle
  getirir (sistem paketleri, swap, venv'ler, Playwright, TTS modelleri,
  systemd, nginx, opsiyonel HTTPS). Token/API key gerekmez.
- Yeni: `deploy/systemd/instube.service` — **InsTube artık sistem Python'u
  değil, kendi `.venv`'ini kullanıyor** (`instube/.venv/bin/python`).
  Sebep: aynı sunucudaki başka bir proje sistem paketlerini düşürdüğünde
  InsTube kırılıyordu (supertonic-web'de 05.08'de httpx yüzünden yaşandı).
- Depodaki eski `instube/instube.service` (sistem Python'lu) DURUYOR ve
  **mevcut sunucuda hâlâ o çalışıyor** — bootstrap yalnızca yeni kurulumda
  yenisini yazıyor. Mevcut sunucuyu venv'e geçirmek istersen:
  `bash deploy/bootstrap.sh` tekrar çalıştırılabilir (idempotent).
- **Dikkat:** InsTube bağımlılıkları boş bir venv'de test edildi, sorunsuz
  kuruldu (`supertonic 1.3.1` dahil — torch değil, onnxruntime çekiyor) ve
  `app.py` ayar dosyası olmadan import edilebiliyor. Ama bootstrap'ın TAMAMI
  gerçek bir sunucuda hiç çalıştırılmadı; ilk çalıştıran sonucu buraya yazsın.

### 17.08.2026 — Oturumların birbirini ezmesini önleyen düzen kuruldu
**Commit:** `bu commit` · **Dal:** `claude/instube-session-conflicts-6kwi9r` · **Durum:** sunucu gerektirmez (sadece depo düzeni)

- Yeni: bu günlük dosyası (`instube/DEGISIKLIK-GUNLUGU.md`).
- Yeni: `.claude/hooks/session-start.sh` + `.claude/settings.json` — her yeni
  oturum açıldığında otomatik olarak "bu kopya main'in kaç commit gerisinde,
  InsTube'a en son ne yapıldı" raporunu yazar ve eski kopyayla çalışmayı
  engeller.
- Güncellendi: `CLAUDE.md` → "Oturum çakışmaları" bölümü (tek dal kuralı).
- **Tespit edilen asıl sebep:** InsTube kodu 05.08.2026'daki ilk commit'ten
  sonra main'e hiç girmemiş. Oturumlar `claude/*` dallarına push ediyor,
  o dallar main'e alınmadan bırakılıyor; uzakta 26 tane böyle dal birikmiş.
  Bir sonraki oturum eski main'den başlayınca öncekinin işini görmüyor ve
  üzerine yazıyor.
- **Dikkat / yarım kalan iş:** `claude/*` dallarının içinde main'e girmemiş
  InsTube işi olabilir. Kontrol:
  `git ls-remote --heads origin 'refs/heads/claude/*'` ile dalları listele,
  sonra her biri için `git log origin/main..origin/<dal> -- instube/`.
  Değerli olan varsa main'e al, kalanları sil.
