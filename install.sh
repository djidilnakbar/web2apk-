#!/usr/bin/env bash
# Langkah akhir "make update".
# Hapus perintah "web2apk" dari versi sebelumnya, hanya jika dibuat oleh proyek ini.
CMD="${PREFIX:-$HOME/.local}/bin/web2apk"
if grep -q "dibuat oleh web2apk install" "$CMD" 2>/dev/null; then
  rm -f "$CMD"
fi
printf '\n  ✓ Pembaruan selesai.\n'
bash "$(dirname "$0")/menu.sh"
