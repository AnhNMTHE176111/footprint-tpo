#!/bin/bash
# Build 2 indicator TPO tren Linux bang cach CONCAT ProfileEngine.cs vao dau moi file.
# Moi `using` trong cac file nam BEN TRONG namespace -> noi file hop le.
#   Usage: ./build-tpo.sh            (build ca 2)
#          ./build-tpo.sh daily      (chi DailyTpoBias)
#          ./build-tpo.sh zones      (chi SessionZones)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
ENGINE="$HERE/ProfileEngine.cs"
TMP="$(mktemp -d)"
QW="$HOME/quantower-libs/qw-build.sh"
DEPLOY="$HOME/quantower-libs/qw-deploy.sh"

build_one() {
  local src="$1" asm="$2"
  cat "$HERE/../shared/ZoneCall.cs" "$ENGINE" "$src" > "$TMP/$asm.cs"
  bash "$QW" "$TMP/$asm.cs" "$asm"
  # qw-build.sh xuat vao <dirname src>/dist; gom lai ve dist cua suite
  mkdir -p "$HERE/dist"
  cp "$TMP/dist/$asm.dll" "$HERE/dist/$asm.dll" 2>/dev/null || \
    cp "$(dirname "$TMP/$asm.cs")/dist/$asm.dll" "$HERE/dist/$asm.dll"
  echo "==> $HERE/dist/$asm.dll"
  # tu dong nap vao Optimus Flow — ca 2 indicator TPO nam trong thu muc "TPO Suite"
  [ -f "$DEPLOY" ] && bash "$DEPLOY" "$HERE/dist/$asm.dll" "TPO Suite"
}

case "${1:-all}" in
  daily) build_one "$HERE/DailyTpoBias.cs" DailyTpoBias ;;
  zones) build_one "$HERE/SessionZones.cs" SessionZones ;;
  *)     build_one "$HERE/DailyTpoBias.cs" DailyTpoBias
         build_one "$HERE/SessionZones.cs" SessionZones ;;
esac
rm -rf "$TMP"
