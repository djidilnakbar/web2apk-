#!/usr/bin/env bash
# Perbarui web2apk dari repositori git. Gagal memperbarui tidak boleh menghalangi aplikasi.

main() {
  cd "$(dirname "$0")" || return 0
  rm -f .update-gagal
  # Warna hanya dipakai di terminal
  local G="" Y="" R=""
  if [ -t 1 ]; then G=$'\e[32m' Y=$'\e[33m' R=$'\e[0m'; fi
  say() { printf '  %s\n' "$1"; }
  ok() { printf '  %s✓%s %s\n' "$G" "$R" "$1"; }
  warn() { printf '  %s!%s %s\n' "$Y" "$R" "$1"; }

  if ! command -v git >/dev/null || [ ! -d .git ]; then
    warn "Pembaruan otomatis belum aktif. Pasang melalui git clone."
    return 0
  fi
  if ! git rev-parse --verify -q '@{upstream}' >/dev/null; then
    warn "Pembaruan otomatis belum aktif. Cabang belum terhubung ke GitHub."
    return 0
  fi

  say "Memeriksa pembaruan..."
  local limit=()
  command -v timeout >/dev/null && limit=(timeout 20)
  if ! GIT_TERMINAL_PROMPT=0 "${limit[@]}" git fetch -q 2>/dev/null; then
    touch .update-gagal
    warn "Tidak dapat memeriksa pembaruan. Versi yang terpasang tetap digunakan."
    return 0
  fi

  local old new
  old=$(git rev-parse HEAD)
  new=$(git rev-parse '@{upstream}')
  if [ "$old" = "$new" ] && git diff --quiet HEAD; then
    ok "Tidak ada pembaruan."
    say "  Anda sudah menggunakan versi terbaru."
    return 0
  fi
  say "Menyamakan dengan GitHub..."
  # Repo GitHub jadi acuan. Perubahan di HP disimpan di git stash, bukan di folder cadangan.
  if ! git diff --quiet HEAD; then
    git -c user.name=web2apk -c user.email=web2apk@localhost stash push -q
  fi
  # File yang diabaikan Git (telegram.env) tidak tersentuh
  if ! git reset -q --hard "$new"; then
    touch .update-gagal
    warn "Pembaruan gagal dipasang (cek: git status)."
    return 0
  fi
  if ! python -c "import web2apk.server" >/dev/null 2>&1; then
    git reset -q --hard "$old"
    touch .update-gagal
    warn "Versi baru bermasalah. Versi sebelumnya dipulihkan."
    return 0
  fi
  ok "Pembaruan berhasil dipasang."
  say "  Anda menggunakan versi terbaru."
}

main "$@"
exit 0
