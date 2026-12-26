#!/usr/bin/env bash
# Daftar pilihan, dipakai oleh "make" dan di akhir "make update".
# Sekaligus memasang perintah singkat mw, mt, mu di ~/.bashrc.
DIR="$(cd "$(dirname "$0")" && pwd)"
RC="$HOME/.bashrc"
touch "$RC"
sed -i '/# web2apk-singkat$/d' "$RC"
[ -z "$(tail -c1 "$RC")" ] || echo >> "$RC"
for pair in mw:web mt:tele mu:update; do
  printf "alias %s='make --no-print-directory -C %q %s' # web2apk-singkat\n" \
    "${pair%:*}" "$DIR" "${pair#*:}" >> "$RC"
done

printf '\n  Web ke APK - pilih salah satu:\n\n'
printf '    mw   Buka di Chrome\n'
printf '    mt   Jalankan bot Telegram\n'
printf '    mu   Perbarui aplikasi\n\n'
