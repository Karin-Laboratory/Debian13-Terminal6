#!/usr/bin/env python3
"""Verify a completed generic CUNIT artifact directory before comparing runs."""
import hashlib
import subprocess
import sys
from pathlib import Path

def require(condition, message):
    if not condition:
        raise SystemExit(f'ARTIFACT_VERIFICATION_FAIL: {message}')

root = Path(sys.argv[1])
receipt = dict(line.split('=', 1) for line in (root / 'BUILD-RECEIPT.txt').read_text().splitlines())
require(receipt['kernelrelease'] == '6.18.63-cunit-dev1', "receipt['kernelrelease'] == '6.18.63-cunit-dev1'")
require(receipt['source_archive_sha256'] == '81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71', "receipt['source_archive_sha256'] == '81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71'")
require(receipt['source_commit'] == '1cdda838e8475edf89b73ff0cc952005dd0b1fa7', "receipt['source_commit'] == '1cdda838e8475edf89b73ff0cc952005dd0b1fa7'")
require(int(receipt['module_count']) > 0, "int(receipt['module_count']) > 0")
require('build_exit_code=0' in (root / 'kernel-build.log').read_text(), "'build_exit_code=0' in (root / 'kernel-build.log').read_text()")
for line in (root / 'SHA256SUMS').read_text().splitlines():
    expected, name = line.split(maxsplit=1)
    path = root / name
    assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected, name
for line in (root / 'modules.sha256').read_text().splitlines():
    expected, name = line.split(maxsplit=1)
    path = root / name
    assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected, name
require(len(list((root / 'modules-root').rglob('*.ko'))) == int(receipt['module_count']), "len(list((root / 'modules-root').rglob('*.ko'))) == int(receipt['module_count'])")
manifest_script = Path(__file__).with_name('module-manifest.py')
actual = subprocess.check_output([sys.executable, str(manifest_script), str(root / 'modules-root')])
require(actual == (root / 'modules.manifest').read_bytes(), "actual == (root / 'modules.manifest').read_bytes()")
require((root / 'Image').read_bytes()[0x38:0x3c] == b'ARM\x64', "(root / 'Image').read_bytes()[0x38:0x3c] == b'ARM\\x64'")
dtb = (root / 'mt6990-air-terminal-6.dtb').read_bytes()
require(len(dtb) == 272 and dtb[:4] == bytes.fromhex('d00dfeed'), "len(dtb) == 272 and dtb[:4] == bytes.fromhex('d00dfeed')")
require(b'NONBOOTABLE_DTS_SKELETON' in (root / 'STATUS.txt').read_bytes(), "b'NONBOOTABLE_DTS_SKELETON' in (root / 'STATUS.txt').read_bytes()")
print('ARTIFACT_VERIFICATION_PASS')
