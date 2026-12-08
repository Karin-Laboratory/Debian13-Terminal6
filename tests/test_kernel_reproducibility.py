"""Small synthetic checks for the generic kernel build contracts."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'scripts/kernel/build-cunit-dev-kernel.sh'
MANIFEST = ROOT / 'scripts/kernel/module-manifest.py'
COMPARE = ROOT / 'scripts/kernel/compare-cunit-builds.py'


def test_release_defined_once():
    recipe = BUILD.read_text()
    assert 'LOCALVERSION=-cunit-dev1' not in recipe
    assert '6.18.63-cunit-dev1-cunit-dev1' not in recipe
    assert 'CONFIG_LOCALVERSION="-cunit-dev1"' in (ROOT / 'kernel/cunit-dev1.fragment').read_text()


def test_bad_archive_hash_rejected(tmp_path):
    archive = tmp_path / 'bad.tar.xz'
    archive.write_bytes(b'bad')
    result = subprocess.run(['bash', str(BUILD), str(archive), str(tmp_path / 'work'), str(tmp_path / 'artifacts')], capture_output=True, text=True)
    assert result.returncode != 0
    assert 'source archive hash mismatch' in result.stderr
    assert not (tmp_path / 'work').exists()


def test_existing_artifacts_rejected(tmp_path):
    archive = tmp_path / 'bad.tar.xz'
    archive.write_bytes(b'bad')
    artifacts = tmp_path / 'artifacts'
    artifacts.mkdir()
    sentinel = artifacts / 'sentinel'
    sentinel.write_text('untouched')
    result = subprocess.run(['bash', str(BUILD), str(archive), str(tmp_path / 'work'), str(artifacts)], capture_output=True)
    assert result.returncode != 0
    assert sentinel.read_text() == 'untouched'


def test_dangling_artifact_symlink_rejected(tmp_path):
    archive = tmp_path / 'bad.tar.xz'
    archive.write_bytes(b'bad')
    artifacts = tmp_path / 'artifacts'
    artifacts.symlink_to(tmp_path / 'missing')
    result = subprocess.run(['bash', str(BUILD), str(archive), str(tmp_path / 'work'), str(artifacts)], capture_output=True)
    assert result.returncode != 0
    assert artifacts.is_symlink()


def test_module_manifest_records_mode_hash_and_symlink(tmp_path):
    tree = tmp_path / 'modules'
    tree.mkdir()
    (tree / 'a.ko').write_bytes(b'abc')
    (tree / 'a.ko').chmod(0o644)
    (tree / 'link').symlink_to('a.ko')
    out = subprocess.check_output([sys.executable, str(MANIFEST), str(tree)], text=True)
    assert 'a.ko\t0644\tfile\tba7816bf' in out
    assert 'link\t0777\tsymlink\ta.ko' in out


def test_compare_detects_mismatch(tmp_path):
    a, b = tmp_path / 'a', tmp_path / 'b'
    a.mkdir(); b.mkdir()
    for name in ('Image', 'mt6990-air-terminal-6.dtb', 'Module.symvers', 'System.map', 'kernel.config', 'vmlinux', 'modules.manifest', 'modules.sha256', 'source-manifest.tsv', 'STATUS.txt'):
        (a / name).write_text('same')
        (b / name).write_text('same')
    for root in (a, b):
        (root / 'BUILD-RECEIPT.txt').write_text(''.join(f'{key}=same\n' for key in (
            'kernelrelease', 'source_commit', 'source_archive_sha256', 'dts_sha256',
            'config_fragment_sha256', 'patch_sha256', 'source_manifest_sha256',
            'recipe_sha256', 'module_count')))
        (root / 'kernel-build.log').write_text('source_archive_sha256=same\nrecipe_sha256=same\nenvironment=same\n')
    ok = subprocess.run([sys.executable, str(COMPARE), str(a), str(b)], capture_output=True, text=True)
    assert ok.returncode == 0 and 'REPRODUCIBLE_BUILD_PASS' in ok.stdout
    (b / 'Image').write_text('different')
    bad = subprocess.run([sys.executable, str(COMPARE), str(a), str(b)], capture_output=True, text=True)
    assert bad.returncode == 1 and 'REPRODUCIBLE_BUILD_PARTIAL' in bad.stdout


def test_artifact_verifier_receipt_and_manifest(tmp_path):
    import hashlib
    verifier = ROOT / 'scripts/kernel/verify-cunit-build.py'
    tree = tmp_path / 'modules-root'
    tree.mkdir()
    (tree / 'a.ko').write_bytes(b'module')
    manifest = subprocess.check_output([sys.executable, str(MANIFEST), str(tree)])
    (tmp_path / 'modules.manifest').write_bytes(manifest)
    image = bytearray(64)
    image[0x38:0x3c] = b'ARM\x64'
    (tmp_path / 'Image').write_bytes(image)
    (tmp_path / 'mt6990-air-terminal-6.dtb').write_bytes(bytes.fromhex('d00dfeed') + bytes(268))
    (tmp_path / 'STATUS.txt').write_text('NONBOOTABLE_DTS_SKELETON')
    (tmp_path / 'kernel-build.log').write_text('build_exit_code=0\n')
    (tmp_path / 'BUILD-RECEIPT.txt').write_text(
        'kernelrelease=6.18.63-cunit-dev1\n'
        'source_archive_sha256=81764a545072d160748beff4d9de2e7d95aa9f16e8261110288f067a2cc61d71\n'
        'source_commit=1cdda838e8475edf89b73ff0cc952005dd0b1fa7\n'
        'module_count=1\n')
    (tmp_path / 'modules.sha256').write_text(hashlib.sha256(b'module').hexdigest() + '  modules-root/a.ko\n')
    names = ('Image', 'mt6990-air-terminal-6.dtb', 'STATUS.txt', 'BUILD-RECEIPT.txt', 'modules.manifest')
    (tmp_path / 'SHA256SUMS').write_text(''.join(hashlib.sha256((tmp_path / n).read_bytes()).hexdigest() + '  ' + n + '\n' for n in names))
    ok = subprocess.run([sys.executable, str(verifier), str(tmp_path)], capture_output=True, text=True)
    assert ok.returncode == 0, ok.stderr
    (tree / 'a.ko').write_bytes(b'tampered')
    bad = subprocess.run([sys.executable, str(verifier), str(tmp_path)], capture_output=True, text=True)
    assert bad.returncode != 0


def test_existing_workdir_rejected(tmp_path):
    archive = tmp_path / 'bad.tar.xz'
    archive.write_bytes(b'bad')
    work = tmp_path / 'work'
    work.mkdir()
    sentinel = work / 'sentinel'
    sentinel.write_text('untouched')
    result = subprocess.run(['bash', str(BUILD), str(archive), str(work), str(tmp_path / 'artifacts')], capture_output=True)
    assert result.returncode != 0
    assert sentinel.read_text() == 'untouched'


def test_failed_build_preserves_log(tmp_path):
    archive = tmp_path / 'fake.tar.xz'
    archive.write_bytes(b'fake')
    stubs = tmp_path / 'stubs'
    stubs.mkdir()
    sha = stubs / 'sha256sum'
    sha.write_text('#!/bin/sh\nif [ "$1" = -c ]; then cat >/dev/null; exit 0; fi\nexec /usr/bin/sha256sum "$@"\n')
    sha.chmod(0o755)
    tar = stubs / 'tar'
    tar.write_text('#!/bin/sh\necho synthetic_tar_failure >&2\nexit 42\n')
    tar.chmod(0o755)
    env = {**os.environ, 'PATH': str(stubs) + os.pathsep + os.environ['PATH']}
    artifacts = tmp_path / 'artifacts'
    result = subprocess.run(['bash', str(BUILD), str(archive), str(tmp_path / 'work'), str(artifacts)], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    log = artifacts / 'kernel-build.log'
    for _ in range(100):
        if log.exists() and 'build_exit_code=42' in log.read_text():
            break
        import time
        time.sleep(0.01)
    assert 'synthetic_tar_failure' in log.read_text()
    assert 'build_exit_code=42' in log.read_text()
    assert not (artifacts / 'BUILD-RECEIPT.txt').exists()
