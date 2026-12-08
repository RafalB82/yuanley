#!/usr/bin/env bash
# Zbuduj obraz OpenWrt dla YuanLey YS100-0008MS (Realtek RTL9303 / rtl930x).
#
# Używa osobnego klonu OpenWrt w ./openwrt (nie miesza z innymi drzewami,
# np. OpenWrt dla BananaPi BPI-R4 w /home/rafal/OpenWRT).
#
# Użycie:  tools/build_openwrt.sh [--jobs N]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OW="$ROOT/openwrt"
JOBS="$(nproc)"
[[ "${1:-}" == "--jobs" ]] && JOBS="$2"

[[ -d "$OW" ]] || { echo "BŁĄD: brak $OW (najpierw git clone)"; exit 1; }

echo "== 1. Wgranie portu YuanLey do drzewa OpenWrt =="
cp -v "$ROOT/openwrt-port/rtl9303_yuanley_ys100-0008ms.dts" \
      "$OW/target/linux/realtek/dts/"

MK="$OW/target/linux/realtek/image/rtl930x.mk"
if ! grep -q "Device/yuanley_ys100-0008ms" "$MK"; then
    printf '\n' >> "$MK"
    cat "$ROOT/openwrt-port/rtl930x.mk.fragment" >> "$MK"
    echo "dopisano profil do rtl930x.mk"
else
    echo "profil już jest w rtl930x.mk"
fi

echo "== 2. Feeds =="
cd "$OW"
./scripts/feeds update -a
./scripts/feeds install -a

echo "== 3. Konfiguracja (target realtek/rtl930x, urządzenie YuanLey) =="
cat > .config <<'EOF'
CONFIG_TARGET_realtek=y
CONFIG_TARGET_realtek_rtl930x=y
CONFIG_TARGET_realtek_rtl930x_DEVICE_yuanley_ys100-0008ms=y
EOF
make defconfig

echo "== 4. Weryfikacja wybranego profilu =="
grep -E "CONFIG_TARGET_realtek|DEVICE_yuanley" .config || true

echo "== 5. Budowanie (-j$JOBS) =="
make -j"$JOBS"

echo
echo "== Gotowe. Obrazy w: $OW/bin/targets/realtek/rtl930x/ =="
ls -la "$OW/bin/targets/realtek/rtl930x/" 2>/dev/null || true
