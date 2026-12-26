#!/usr/bin/env bash
# Daftar pilihan, dipakai oleh "make" dan di akhir "make update".
# Sekaligus memasang perintah singkat mk, mw, mt, mu di ~/.bashrc.
DIR="$(cd "$(dirname "$0")" && pwd)"
RC="$HOME/.bashrc"
touch "$RC"
sed -i '/# web2apk-singkat$/d' "$RC"
[ -z "$(tail -c1 "$RC")" ] || echo >> "$RC"
for pair in mk:menu mw:web mt:tele mu:update; do
  printf "alias %s='make --no-print-directory -C %q %s' # web2apk-singkat\n" \
    "${pair%:*}" "$DIR" "${pair#*:}" >> "$RC"
done

# Di Termux: pasang juga sebagai program, agar langsung jalan tanpa "source".
if [ -n "${PREFIX:-}" ]; then
  for pair in mk:menu mw:web mt:tele mu:update; do
    cmd="$PREFIX/bin/${pair%:*}"
    # jangan menimpa program lain yang namanya sama
    if [ ! -e "$cmd" ] || grep -q web2apk-singkat "$cmd" 2>/dev/null; then
      printf '#!%s/bin/bash\n# web2apk-singkat\nexec make --no-print-directory -C %q %s "$@"\n' \
        "$PREFIX" "$DIR" "${pair#*:}" > "$cmd"
      chmod +x "$cmd"
    fi
  done
fi

# Warna hanya dipakai di terminal
B="" GOLD="" G="" D="" R=""
if [ -t 1 ]; then B=$'\e[1m' GOLD=$'\e[38;5;220m' G=$'\e[38;5;84m' D=$'\e[38;5;245m' R=$'\e[0m'; fi
row() { printf '  %s%-4s%s%s%-13s%s: %s\n' "$G$B" "$1" "$R" "$D" "$2" "$R" "$3"; }
line='------------------------------------'

printf '\n  %sWEB2APK%s\n  %s%s%s\n' "$GOLD$B" "$R" "$GOLD" "$line" "$R"
row mw "make web" "Buka di Chrome"
row mt "make tele" "Bot Telegram"
row mu "make update" "Perbarui"
printf '  %s%s%s\n\n' "$GOLD" "$line" "$R"
