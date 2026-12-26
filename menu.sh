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
B="" R="" GOLD="" LIGHT="" DEEP="" GREEN="" CYAN="" PINK="" GREY="" WHITE=""
if [ -t 1 ]; then
  e=$'\e[38;5;'
  B=$'\e[1m' R=$'\e[0m'
  GOLD="${e}220m" LIGHT="${e}229m" DEEP="${e}178m" GREEN="${e}84m" CYAN="${e}87m"
  PINK="${e}212m" GREY="${e}245m" WHITE="${e}255m"
fi
line='══════════════════════════════════'   # lebar isi bingkai: 34 kolom
edge() { printf '  %s%s%s%s%s\n' "$DEEP" "$1" "$line" "$2" "$R"; }
side() { printf '  %s║%s%b%s║%s\n' "$DEEP" "$R" "$1" "$DEEP" "$R"; }
# warna, tanda, perintah singkat, keterangan, perintah lengkap
row() { side "$(printf ' %s%s %s%s %s%-14s  %s%-11s %s' "$1$B" "$2" "$3" "$R" "$WHITE" "$4" "$GREY" "$5" "$R")"; }
blank() { side '                                  '; }

printf '\n'
edge ╔ ╗
blank
side "        ${GOLD}${B}◆  ${LIGHT}W E B 2 A P K  ${GOLD}◆${R}       "
side "     ${GREY}Website menjadi aplikasi${R}     "
blank
edge ╠ ╣
blank
row "$CYAN" "◈" mw "Buka di Chrome" "make web"
row "$GREEN" "●" mt "Bot Telegram" "make tele"
row "$PINK" "↻" mu "Perbarui" "make update"
blank
edge ╚ ╝
printf '\n'
