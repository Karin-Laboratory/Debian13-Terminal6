#!/usr/bin/env python3
"""Compare two independent build outputs, excluding run-specific logs/receipts."""
import hashlib
import sys
from pathlib import Path

names = ('Image', 'mt6990-air-terminal-6.dtb', 'Module.symvers',
         'System.map', 'kernel.config', 'vmlinux', 'modules.manifest',
         'modules.sha256', 'source-manifest.tsv', 'STATUS.txt')
a, b = (Path(x) for x in sys.argv[1:3])
failed = False
for name in names:
    data = []
    for root in (a, b):
        path = root / name
        data.append(hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else 'MISSING')
    same = data[0] == data[1] and data[0] != 'MISSING'
    print(f'{name}\t{"PASS" if same else "FAIL"}\t{data[0]}\t{data[1]}')
    failed |= not same
def receipt(root):
    return dict(line.split('=', 1) for line in (root / 'BUILD-RECEIPT.txt').read_text().splitlines())

ra, rb = receipt(a), receipt(b)
for key in ('kernelrelease', 'source_commit', 'source_archive_sha256',
            'dts_sha256', 'config_fragment_sha256', 'patch_sha256',
            'source_manifest_sha256', 'recipe_sha256', 'module_count'):
    same = ra.get(key) == rb.get(key) and ra.get(key) is not None
    print(f'receipt:{key}\t{"PASS" if same else "FAIL"}\t{ra.get(key)}\t{rb.get(key)}')
    failed |= not same
for key in ('source_archive_sha256=', 'recipe_sha256=', 'environment='):
    def from_log(root):
        return next((line for line in (root / 'kernel-build.log').read_text().splitlines() if line.startswith(key)), None)
    same = from_log(a) == from_log(b) and from_log(a) is not None
    print(f'log:{key[:-1]}\t{"PASS" if same else "FAIL"}')
    failed |= not same
print('REPRODUCIBLE_BUILD_PARTIAL' if failed else 'REPRODUCIBLE_BUILD_PASS')
raise SystemExit(1 if failed else 0)
