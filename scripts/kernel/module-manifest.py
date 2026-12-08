#!/usr/bin/env python3
"""Canonical module tree manifest: relative path, mode, type, target or SHA-256."""
import hashlib
import os
import stat
import sys
from pathlib import Path

root = Path(sys.argv[1])
for path in sorted(root.rglob('*')):
    rel = path.relative_to(root).as_posix()
    st = path.lstat()
    mode = format(stat.S_IMODE(st.st_mode), '04o')
    if path.is_symlink():
        print(f'{rel}\t{mode}\tsymlink\t{os.readlink(path)}')
    elif path.is_file():
        print(f'{rel}\t{mode}\tfile\t{hashlib.sha256(path.read_bytes()).hexdigest()}')
    elif path.is_dir():
        print(f'{rel}\t{mode}\tdir\t-')
    else:
        raise SystemExit(f'unexpected entry: {rel}')
