.PHONY: menu web tele update password config paket clear deps setup test
.DEFAULT_GOAL := menu

TOOLS := python aapt2 javac d8 apksigner keytool cloudflared

# Hanya tampilkan pilihan, tidak menjalankan apa pun
menu: clear
	@printf '\n  Web ke APK - pilih salah satu:\n\n'
	@printf '    make web     Buka di Chrome\n'
	@printf '    make tele    Jalankan bot Telegram\n'
	@printf '    make update  Perbarui aplikasi\n\n'

# Versi web lokal, dibuka di Chrome
web: clear deps
	-@pkill -f "[p]ython -m web2apk"; sleep 1
	@python -m web2apk

# Bot Telegram dan panel admin
tele: clear deps config
	-@pkill -f "[p]ython -m web2apk"; sleep 1
	@python -m web2apk.telegram

# Ubah token, ID, atau password admin
password:
	@nano telegram.env

# Siapkan telegram.env sekali saja
config:
	@if [ ! -f telegram.env ]; then \
	  old="$$(find "$$HOME" -name telegram.env 2>/dev/null | head -n1)"; \
	  if [ -n "$$old" ]; then cp "$$old" telegram.env; \
	  else \
	    printf '  Token bot dari BotFather : '; read -r token; \
	    printf '  ID Telegram Anda (angka) : '; read -r id; \
	    if [ -z "$$token" ] || [ -z "$$id" ]; then echo "  Token dan ID wajib diisi."; exit 1; fi; \
	    printf 'BOT_TOKEN=%s\nOWNER_ID=%s\n' "$$token" "$$id" > telegram.env; \
	  fi; \
	  chmod 600 telegram.env; \
	fi
	@if ! grep -q '^ADMIN_PASSWORD=.' telegram.env; then \
	  printf '\nADMIN_PASSWORD=%s\n' "$$(python -c 'import secrets; print(secrets.token_urlsafe(9))')" >> telegram.env; \
	  echo "  Password admin dibuat otomatis. Lihat atau ubah dengan: make password"; \
	fi

# Pasang web2apk-lengkap.zip terbaru dari folder Download, sekali per unduhan
paket:
	@z="$$(ls -t "$$HOME"/storage/downloads/web2apk-lengkap*.zip 2>/dev/null | head -n1)"; \
	if [ -n "$$z" ] && { [ ! -e .paket ] || [ "$$z" -nt .paket ]; }; then \
	  command -v unzip >/dev/null || pkg install -y unzip || exit 1; \
	  tmp="$$(mktemp -d)"; trap 'rm -rf "$$tmp"' EXIT; \
	  unzip -q "$$z" -d "$$tmp" && [ -f "$$tmp/web2apk-main/Makefile" ] || { echo "  Zip rusak, unduh ulang."; exit 1; }; \
	  cadangan="$$HOME/web2apk-cadangan-$$(date +%Y%m%d-%H%M%S)"; \
	  cp -r . "$$cadangan" && cp -r "$$tmp/web2apk-main/." . && touch .paket && \
	  echo "  Pembaruan dipasang. Cadangan: $$cadangan"; \
	else echo "  Tidak ada zip baru di folder Download."; fi

# Bersihkan layar dan riwayat gulir, hanya di terminal
clear:
	@if [ -t 1 ]; then printf '\033[H\033[2J\033[3J'; fi

# Pasang alat build hanya jika ada yang belum tersedia
deps:
	@ok=1; for t in $(TOOLS); do command -v $$t >/dev/null || ok=0; done; \
	[ -f android.jar ] || [ -f "$$HOME/web2apk/android.jar" ] || ok=0; \
	[ $$ok = 1 ] || bash setup.sh

setup:
	@bash setup.sh

update: clear paket
	@bash update.sh
	@$(MAKE) --no-print-directory deps
	@bash install.sh

test:
	@python -m unittest discover -s tests -v
