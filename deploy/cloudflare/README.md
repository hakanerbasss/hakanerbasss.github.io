# cv.wizaicorp.com (Cloudflare Worker)

CV'yi `https://cv.wizaicorp.com/` adresinde gösterir, sunucuya bağlı değildir.
GitHub Pages ayarlarında özel alan adı **yoktur** (bilerek): bağlansaydı tüm
`hakanerbasss.github.io` adresleri yönlenirdi; `app-ads.txt` (AdMob) ve mağazalardaki
gizlilik sayfası adresleri risk altına girerdi.

## Kurulum (Cloudflare paneli)
1. Workers & Pages → Create → **Create Worker** → ad: `cv-site` → Deploy → **Edit code**
2. `deploy/cloudflare/cv-worker.js` içeriğini yapıştır → **Deploy**
3. Worker → Settings → **Domains & Routes** → Add → **Custom Domain** → `cv.wizaicorp.com`
   (varsa önce DNS'teki eski `cv` kaydını sil; Cloudflare kaydı ve sertifikayı kendisi kurar)
4. Kontrol: `https://cv.wizaicorp.com/` → `/cv/` açılmalı; PDF: `/cv/Hakan-Erbas-CV.pdf`

## Notlar
- Sadece GET/HEAD kabul eder. Kök (`/`) `/cv/`'ye yönlenir; diğer yollar github.io'dan aynen gelir.
- `sitebot/config.py` → `RESERVED_SUBDOMAINS` içinde `cv` ayrılmıştır.
