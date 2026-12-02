#!/usr/bin/env bash
# Transfer servisini kurar/günceller. TEKRAR ÇALIŞTIRILABİLİR.
# Diğer servislere (tts, instube, bathonea, whatsapp, sitebot, kripto-bot, atık-toplama)
# DOKUNMAZ: sistem Python'una pip yok, başka servis restart yok, nginx'te sadece
# yeni bir dosya eklenir ve `nginx -t` geçmezse geri alınır.
#   DOMAIN=transfer.wizaicorp.com bash transfer/setup.sh          (HTTP)
#   DOMAIN=transfer.wizaicorp.com SSL=1 bash transfer/setup.sh    (+ certbot, DNS hazırsa)
set -euo pipefail
DOMAIN="${DOMAIN:?DOMAIN=transfer.ornek.com ver}"
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PORT=8004
ENVF=/root/kodbox.env

# 1) Port başkasında mı?
if ss -ltn "sport = :$PORT" | grep -q LISTEN && ! systemctl is-active --quiet transfer; then
  echo "HATA: $PORT portu başka bir şey tarafından kullanılıyor, durduruldu." >&2; exit 1
fi

# 2) Kendi venv'i (sistem Python'u değişmez)
[ -d "$REPO_DIR/transfer/.venv" ] || python3 -m venv "$REPO_DIR/transfer/.venv"
"$REPO_DIR/transfer/.venv/bin/pip" install -q -r "$REPO_DIR/transfer/requirements.txt"

# 3) Ayar dosyası (repo dışı). Parola yoksa rastgele üretilir ve BİR KEZ gösterilir.
if [ ! -f "$ENVF" ]; then
  P="$(python3 -c 'import secrets;print(secrets.token_urlsafe(12))')"
  umask 077
  printf 'KODBOX_PASS=%s\nKODBOX_DATA=/root/kodbox-data\n' "$P" > "$ENVF"
  echo ">>> Yükleme parolası: $P   (değiştirmek için $ENVF dosyasını düzenle, sonra: systemctl restart transfer)"
fi
mkdir -p /root/kodbox-data && chmod 700 /root/kodbox-data

# 4) systemd
sed "s|__REPO_DIR__|$REPO_DIR|g" "$REPO_DIR/deploy/systemd/transfer.service" > /etc/systemd/system/transfer.service
systemctl daemon-reload
systemctl enable transfer >/dev/null 2>&1
systemctl restart transfer      # SADECE transfer

# 5) nginx: yeni dosya ekle, test et, geçmezse geri al
SA=/etc/nginx/sites-available/transfer.conf; SE=/etc/nginx/sites-enabled/transfer.conf
# certbot HTTPS ayarini eklediyse dosyayi EZME (yoksa sertifika ayari silinir, site https'siz kalir)
if [ -f "$SA" ] && grep -q ssl_certificate "$SA"; then
  echo "nginx: transfer.conf zaten HTTPS'li, dokunulmadi"
else
  sed "s|__TRANSFER_DOMAIN__|$DOMAIN|g" "$REPO_DIR/deploy/nginx/transfer.conf" > "$SA"
fi
ln -sf "$SA" "$SE"
if nginx -t 2>/dev/null; then
  systemctl reload nginx
else
  rm -f "$SE"; nginx -t || true
  echo "HATA: nginx testi geçmedi, transfer.conf devre dışı bırakıldı, diğer siteler etkilenmedi." >&2; exit 1
fi

# 6) İsteğe bağlı HTTPS (DNS A kaydı bu sunucuya bakmalı)
if [ "${SSL:-0}" = "1" ]; then certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos --register-unsafely-without-email --redirect; fi

sleep 1
curl -fsS -o /dev/null "http://127.0.0.1:$PORT/" && echo "Transfer çalışıyor → http://$DOMAIN/ (iç port $PORT)"
