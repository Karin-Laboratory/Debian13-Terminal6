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
test ! -e "$WORKDIR" && test ! -L "$WORKDIR" || { echo "refusing existing workdir: $WORKDIR" >&2; exit 2; }
test ! -e "$ARTIFACTS" && test ! -L "$ARTIFACTS" || { echo "refusing existing artifact dir: $ARTIFACTS" >&2; exit 2; }
command -v aarch64-linux-gnu-gcc >/dev/null
command -v dtc >/dev/null
command -v sha256sum >/dev/null
command -v patch >/dev/null
for cmd in make flex bison aarch64-linux-gnu-ld aarch64-linux-gnu-nm aarch64-linux-gnu-objcopy aarch64-linux-gnu-strip tar xz awk find sort xargs; do command -v "$cmd" >/dev/null || { echo "missing dependency: $cmd" >&2; exit 2; }; done
umask 022
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=0
export KBUILD_BUILD_TIMESTAMP='Thu Jan  1 00:00:00 UTC 1970'
export KBUILD_BUILD_USER=terminal6 KBUILD_BUILD_HOST=host-only KBUILD_BUILD_VERSION=1

test "$(aarch64-linux-gnu-gcc -dumpfullversion)" = 14.2.0 || { echo 'toolchain GCC version mismatch' >&2; exit 2; }
test "$(aarch64-linux-gnu-ld --version | head -n1)" = 'GNU ld (GNU Binutils for Debian) 2.44' || { echo 'toolchain binutils version mismatch' >&2; exit 2; }
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
EXPECTED_ARCHIVE=81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71
printf '%s  %s\n' "$EXPECTED_ARCHIVE" "$ARCHIVE" | sha256sum -c - >/dev/null || { echo 'source archive hash mismatch' >&2; exit 2; }
for entry in 'kernel/cunit-dev1.fragment 2861b14e0dbeb86ef36c1bd6a546f0e2df140140a8d83b87155a886245cdaf0b' 'kernel/mt6990-air-terminal-6.dts d6d1c9f596ffc2e2db8a991dfdbca6079c77ec71176ccec6948a2856a9e6d3b5' 'kernel/patches/0001-register-air6-source-only-dtb.patch f4bec4a3c869625b4075c5344154ec159fc73bd9c4255df352bf3cc0ef277401'; do
  read -r path hash <<< "$entry"
  printf '%s  %s\n' "$hash" "$ROOT/$path" | sha256sum -c - >/dev/null || { echo "input hash mismatch: $path" >&2; exit 2; }
done
mkdir -p "$WORKDIR/source" "$WORKDIR/build" "$ARTIFACTS"
exec > >(tee -a "$ARTIFACTS/kernel-build.log") 2>&1
trap 'rc=$?; printf "build_exit_code=%s\nbuild_ended_utc=%s\n" "$rc" "$(date -u +%Y-%m-%dT%H:%M:%SZ)"; exit "$rc"' EXIT
printf 'build_started_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'source_archive_sha256=%s\n' "$(sha256sum "$ARCHIVE" | awk '{print $1}')"
printf 'source_archive=%s\n' "$ARCHIVE"
printf 'source_commit=%s\n' 1cdda838e8475edf89b73ff0cc952005dd0b1fa7
printf 'recipe_sha256=%s\n' "$(sha256sum "$ROOT/scripts/kernel/build-cunit-dev-kernel.sh" | awk '{print $1}')"
printf 'environment=LC_ALL=%s TZ=%s SOURCE_DATE_EPOCH=%s KBUILD_BUILD_TIMESTAMP=%s KBUILD_BUILD_USER=%s KBUILD_BUILD_HOST=%s KBUILD_BUILD_VERSION=%s\n' "$LC_ALL" "$TZ" "$SOURCE_DATE_EPOCH" "$KBUILD_BUILD_TIMESTAMP" "$KBUILD_BUILD_USER" "$KBUILD_BUILD_HOST" "$KBUILD_BUILD_VERSION"
printf 'build_command=make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j2 Image modules; make DTB; make modules_install\n'
uname -a
cat /etc/os-release
aarch64-linux-gnu-gcc --version | head -n 1
aarch64-linux-gnu-ld --version | head -n 1
make --version | head -n 1
dtc --version
flex --version
bison --version
if command -v pahole >/dev/null; then pahole --version; else echo 'pahole=absent'; fi
tar -xJf "$ARCHIVE" -C "$WORKDIR/source" --strip-components=1
test "$(sed -n 's/^VERSION = //p' "$WORKDIR/source/Makefile")" = 6
test "$(sed -n 's/^PATCHLEVEL = //p' "$WORKDIR/source/Makefile")" = 18
test "$(sed -n 's/^SUBLEVEL = //p' "$WORKDIR/source/Makefile")" = 63
SOURCE="$WORKDIR/source"
BUILD="$WORKDIR/build"
export KCFLAGS="-ffile-prefix-map=$WORKDIR=/usr/src/linux-6.18.63"
export KAFLAGS="$KCFLAGS"
export KCPPFLAGS="$KCFLAGS"
printf 'path_normalization=%s\n' "$KCFLAGS"
cp "$ROOT/kernel/cunit-dev1.fragment" "$SOURCE/cunit-dev1.fragment"
cp "$ROOT/kernel/mt6990-air-terminal-6.dts" "$SOURCE/arch/arm64/boot/dts/mediatek/mt6990-air-terminal-6.dts"
patch -d "$SOURCE" -p1 < "$ROOT/kernel/patches/0001-register-air6-source-only-dtb.patch"

make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
"$SOURCE/scripts/kconfig/merge_config.sh" -m -O "$BUILD" "$BUILD/.config" "$SOURCE/cunit-dev1.fragment"
make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- syncconfig
grep -qx 'CONFIG_LOCALVERSION="-cunit-dev1"' "$BUILD/.config"
grep -qx '# CONFIG_LOCALVERSION_AUTO is not set' "$BUILD/.config"


make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j2 Image modules
make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- mediatek/mt6990-air-terminal-6.dtb
test "$(make -s -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- kernelrelease)" = 6.18.63-cunit-dev1

cp "$BUILD/arch/arm64/boot/Image" "$ARTIFACTS/Image"
cp "$BUILD/arch/arm64/boot/dts/mediatek/mt6990-air-terminal-6.dtb" "$ARTIFACTS/mt6990-air-terminal-6.dtb"
cp "$BUILD/.config" "$ARTIFACTS/kernel.config"
cp "$BUILD/Module.symvers" "$ARTIFACTS/Module.symvers"
cp "$BUILD/System.map" "$ARTIFACTS/System.map"
cp "$BUILD/vmlinux" "$ARTIFACTS/vmlinux"
make -C "$SOURCE" O="$BUILD" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- INSTALL_MOD_PATH="$ARTIFACTS/modules-root" modules_install
MOD_BUILD_LINK="$ARTIFACTS/modules-root/lib/modules/6.18.63-cunit-dev1/build"
test "$(readlink "$MOD_BUILD_LINK")" = "$BUILD" || { echo 'unexpected modules build symlink' >&2; exit 2; }
rm -- "$MOD_BUILD_LINK"
printf 'removed_build_symlink=%s\n' "$MOD_BUILD_LINK"
printf '%s\n' 'NOT_A_TERMINAL6_BOOT_IMAGE'  'NOT_FOR_DEVICE' 'NONBOOTABLE_DTS_SKELETON' > "$ARTIFACTS/STATUS.txt"
(
  cd "$ARTIFACTS"
  find modules-root -type f -name '*.ko' -print0 | sort -z | xargs -0r sha256sum > modules.sha256
  python3 "$ROOT/scripts/kernel/module-manifest.py" modules-root > modules.manifest
  cp "$ROOT/kernel/SOURCE-MANIFEST.tsv" source-manifest.tsv
  printf 'kernelrelease=%s\n' '6.18.63-cunit-dev1' > BUILD-RECEIPT.txt
  printf 'source_commit=%s\n' 1cdda838e8475edf89b73ff0cc952005dd0b1fa7 >> BUILD-RECEIPT.txt
  printf 'source_archive_sha256=%s\n' "$(sha256sum "$ARCHIVE" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'dts_sha256=%s\n' "$(sha256sum "$ROOT/kernel/mt6990-air-terminal-6.dts" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'config_fragment_sha256=%s\n' "$(sha256sum "$ROOT/kernel/cunit-dev1.fragment" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'patch_sha256=%s\n' "$(sha256sum "$ROOT/kernel/patches/0001-register-air6-source-only-dtb.patch" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'source_manifest_sha256=%s\n' "$(sha256sum "$ROOT/kernel/SOURCE-MANIFEST.tsv" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'recipe_sha256=%s\n' "$(sha256sum "$ROOT/scripts/kernel/build-cunit-dev-kernel.sh" | awk '{print $1}')" >> BUILD-RECEIPT.txt
  printf 'path_normalization=%s\n' "$KCFLAGS" >> BUILD-RECEIPT.txt
  printf 'module_count=%s\n' "$(find modules-root -type f -name '*.ko' | wc -l)" >> BUILD-RECEIPT.txt
  printf 'build_completed_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> BUILD-RECEIPT.txt
  sha256sum Image mt6990-air-terminal-6.dtb kernel.config Module.symvers System.map vmlinux modules.sha256 modules.manifest source-manifest.tsv STATUS.txt BUILD-RECEIPT.txt > SHA256SUMS
)
