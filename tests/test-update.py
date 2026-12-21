"""Run as a normal user. All package changes are confined to a temporary root."""
from pathlib import Path
import os
import runpy
import subprocess as sp
import tempfile
from unittest.mock import patch

repo = Path(__file__).resolve().parents[1]
local = repo / 'config/includes.chroot/usr/local'
main = runpy.run_path(str(local / 'sbin/pontis-update-admin'))['main']
backend = main.__globals__
run = sp.run

with tempfile.TemporaryDirectory() as name:
    root = Path(name)
    state = root / 'state'
    state.mkdir()
    key = root / 'key'
    pub = root / 'pub'
    run(['openssl', 'genrsa', '-out', key, '2048'], check=True)
    run(['openssl', 'rsa', '-in', key, '-pubout', '-out', pub], check=True)
    # Rootless test namespace cannot map uid 0. Build equivalent user-owned archives.
    script = root / 'build'
    script.write_text((repo / 'tools/pulsar-package').read_text().replace('--root-owner-group', '').replace('cd "$(dirname "$0")/.."', 'cd "$PWD"'))
    os.chdir(repo)
    build = ['bash', script]
    run(build + [state], check=True)
    (state / 'pulsar.deb').rename(state / 'current.deb')
    run(build + [root, 'beta', '1.6-1'], check=True,
        env=dict(os.environ, PONTIS_SIGNING_KEY=str(key)))
    backend.update(ROOT=state, KEY=pub)

    def fetch(url, dest, limit):
        dest.write_bytes((root / dest.name).read_bytes())

    backend['fetch'] = fetch
    db = root / 'var/lib/dpkg'
    (db / 'updates').mkdir(parents=True)
    (db / 'status').touch()

    def isolated(cmd, **kwargs):
        if cmd[:2] == ['dpkg', '--force-confold']:
            cmd = ['dpkg', '--root=' + name, '--log=' + name + '/dpkg.log', '--force-not-root'] + cmd[1:]
        if cmd[0] == 'dpkg-query':
            cmd = ['dpkg-query', '--admindir=' + str(db)] + cmd[1:]
        return run(cmd, **kwargs)

    def version():
        return sp.check_output(['dpkg-query', '-W', '-f=${Version}', 'pontis-pulsar'], text=True)

    def rejected(args):
        try:
            main(args)
        except (ValueError, sp.CalledProcessError):
            return
        raise AssertionError(args)

    with patch.dict(os.environ), patch.object(sp, 'run', isolated):
        isolated(['dpkg', '--force-confold', '-i', state / 'current.deb'], check=True)
        rejected(['check', 'stable'])
        pkg = root / 'pulsar.deb'
        original = pkg.read_bytes()
        pkg.write_bytes(b'bad')
        rejected(['check', 'beta'])
        pkg.write_bytes(original)
        main(['check', 'beta'])
        main(['install', 'beta', '1.6-1'])
        assert version() == '1.6-1'
        main(['rollback'])
        assert version() == '1.5-1'
        (root / 'manifest').write_bytes(b'bad')
        rejected(['check', 'beta'])
        os.chdir(repo)

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
ui = runpy.run_path(str(local / 'bin/pontis-update'))
app = ui['QApplication']([])
window = ui['Updates']()
assert window.channel.count() == 3
print('Pontis Update OK')
