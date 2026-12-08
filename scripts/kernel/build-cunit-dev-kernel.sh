#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Reproducible generic ARM64 development kernel, not a Terminal 6 boot image.
set -euo pipefail

if [[ $# != 3 ]]; then
  echo "usage: $0 SOURCE_TAR_XZ EMPTY_WORKDIR EMPTY_ARTIFACT_DIR" >&2
  exit 2
fi
ARCHIVE=$(realpath -e -- "$1")
WORKDIR=$2
ARTIFACTS=$3
case "$WORKDIR:$ARTIFACTS" in /*:/*) ;; *) echo 'output paths must be absolute' >&2; exit 2;; esac
test ! -e "$WORKDIR" || { echo "refusing existing workdir: $WORKDIR" >&2; exit 2; }
test ! -e "$ARTIFACTS" || { echo "refusing existing artifact dir: $ARTIFACTS" >&2; exit 2; }
command -v aarch64-linux-gnu-gcc >/dev/null
command -v dtc >/dev/null
command -v sha256sum >/dev/null
command -v patch >/dev/null

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
mkdir -p "$WORKDIR/source" "$WORKDIR/build" "$ARTIFACTS"
exec > >(tee -a "$ARTIFACTS/kernel-build.log") 2>&1
printf 'build_started_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'source_archive_sha256=%s\n' "$(sha256sum "$ARCHIVE" | awk '{print $1}')"
printf 'source_archive=%s\n' "$ARCHIVE"
uname -a
aarch64-linux-gnu-gcc --version | head -n 1
aarch64-linux-gnu-ld --version | head -n 1
make --version | head -n 1
dtc --version
tar -xJf "$ARCHIVE" -C "$WORKDIR/source" --strip-components=1
SOURCE="$WORKDIR/source"
BUILD="$WORKDIR/build"
cp "$ROOT/kernel/cunit-dev1.fragment" "$SOURCE/cunit-dev1.fragment"
cp "$ROOT/kernel/mt6990-air-terminal-6.dts" "$SOURCE/arch/arm64/boot/dts/mediatek/mt6990-air-terminal-6.dts"
patch -d "$SOURCE" -p1 < "$ROOT/kernel/patches/0001-register-air6-source-only-dtb.patch"

make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
"$SOURCE/scripts/kconfig/merge_config.sh" -m -O "$BUILD" "$BUILD/.config" "$SOURCE/cunit-dev1.fragment"
make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- syncconfig

export SOURCE_DATE_EPOCH=0
export KBUILD_BUILD_TIMESTAMP='Thu Jan  1 00:00:00 UTC 1970'
export KBUILD_BUILD_USER=terminal6
export KBUILD_BUILD_HOST=host-only
export KBUILD_BUILD_VERSION=1

make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- LOCALVERSION=-cunit-dev1 -j2 Image modules
make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- LOCALVERSION=-cunit-dev1 mediatek/mt6990-air-terminal-6.dtb
test "$(make -s -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- LOCALVERSION=-cunit-dev1 kernelrelease)" = 6.18.63-cunit-dev1-cunit-dev1

cp "$BUILD/arch/arm64/boot/Image" "$ARTIFACTS/Image"
cp "$BUILD/arch/arm64/boot/dts/mediatek/mt6990-air-terminal-6.dtb" "$ARTIFACTS/mt6990-air-terminal-6.dtb"
cp "$BUILD/.config" "$ARTIFACTS/kernel.config"
cp "$BUILD/Module.symvers" "$ARTIFACTS/Module.symvers"
cp "$BUILD/System.map" "$ARTIFACTS/System.map"
cp "$BUILD/vmlinux" "$ARTIFACTS/vmlinux"
make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- LOCALVERSION=-cunit-dev1 INSTALL_MOD_PATH="$ARTIFACTS/modules-root" modules_install
printf '%s\n' 'NOT_A_TERMINAL6_BOOT_IMAGE' 'NOT_FOR_DEVICE' 'NONBOOTABLE_DTS_SKELETON' > "$ARTIFACTS/STATUS.txt"
(
  cd "$ARTIFACTS"
  find modules-root -type f -name '*.ko' -print0 | sort -z | xargs -0r sha256sum > modules.sha256
  sha256sum Image mt6990-air-terminal-6.dtb kernel.config Module.symvers System.map vmlinux modules.sha256 STATUS.txt > SHA256SUMS
  printf 'kernelrelease=%s\n' '6.18.63-cunit-dev1-cunit-dev1' > BUILD-RECEIPT.txt
  printf 'source_archive_sha256=%s\n' "$(sha256sum "$ARCHIVE" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'dts_sha256=%s\n' "$(sha256sum "$ROOT/kernel/mt6990-air-terminal-6.dts" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'config_fragment_sha256=%s\n' "$(sha256sum "$ROOT/kernel/cunit-dev1.fragment" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'patch_sha256=%s\n' "$(sha256sum "$ROOT/kernel/patches/0001-register-air6-source-only-dtb.patch" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'source_manifest_sha256=%s\n' "$(sha256sum "$ROOT/kernel/SOURCE-MANIFEST.tsv" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'recipe_sha256=%s\n' "$(sha256sum "$ROOT/scripts/kernel/build-cunit-dev-kernel.sh" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'module_count=%s\n' "$(find modules-root -type f -name '*.ko' | wc -l)" >> BUILD-RECEIPT.txt
  printf 'build_completed_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> BUILD-RECEIPT.txt
  sha256sum Image mt6990-air-terminal-6.dtb kernel.config Module.symvers System.map vmlinux modules.sha256 STATUS.txt BUILD-RECEIPT.txt > SHA256SUMS
)
