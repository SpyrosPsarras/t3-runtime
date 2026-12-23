#!/usr/bin/env python3
"""Checks on the image inputs that need no built image."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class ImageTests(unittest.TestCase):
    def test_t3_image_installs_a_direct_executable_for_bundled_and_release_layouts(self):
        self.check_t3_image_layouts()

    @unittest.skipUnless(os.geteuid() == 0, 'Non-owner executable check needs root; permission bits are always checked')
    def test_t3_image_executable_runs_as_uid_1000(self):
        self.check_t3_image_layouts(non_owner=True)

    def check_t3_image_layouts(self, non_owner=False):
        dockerfile = (ROOT / 'env/Dockerfile').read_text().replace('\\\n', ' ')
        instruction = next(line[4:] for line in dockerfile.splitlines()
                           if line.startswith('RUN ') and 'ln -sf' in line)
        for layout in ('bundled', 'release', 'download-failed'):
            with self.subTest(layout=layout), tempfile.TemporaryDirectory() as temporary:
                image = Path(temporary)
                image.chmod(0o755)
                tools = image / 'tools'
                cli = tools / 'node_modules/.bin/t3'
                cli.parent.mkdir(parents=True)
                (tools / 'package.json').write_text(json.dumps({'dependencies': {'t3': '^0.1.1-test'}}))
                package = tools / 'node_modules/t3/package.json'
                package.parent.mkdir()
                package.write_text(json.dumps({'version': '0.1.1-test'}))
                bundled = tools / 'node_modules/@t3code/t3-linux-x64/t3'
                release = image / 'opt/t3/runtime/versions/0.1.1-test/t3'
                native = bundled if layout == 'bundled' else release
                if layout == 'bundled':
                    bundled.parent.mkdir(parents=True)
                    bundled.write_text('#!/bin/sh\necho 0.1.1-test\n')
                    bundled.chmod(0o755)
                cli.write_text('''#!/bin/sh
set -eu
test "$1" = --version
if [ "$LAYOUT" = download-failed ]; then exit 23; fi
mkdir -p "$T3CODE_HOME/runtime/versions/0.1.1-test"
printf '#!/bin/sh\\necho 0.1.1-test\\n' > "$T3CODE_HOME/runtime/versions/0.1.1-test/t3"
chmod 700 "$T3CODE_HOME/runtime/versions/0.1.1-test" "$T3CODE_HOME/runtime/versions/0.1.1-test/t3"
''')
                cli.chmod(0o755)
                command = instruction.replace('/tools', str(tools)).replace('/opt/t3', str(image / 'opt/t3'))
                result = subprocess.run(['/bin/sh', '-ec', command], capture_output=True, text=True,
                    env={**os.environ, 'LAYOUT': layout})
                if layout == 'download-failed':
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(cli.is_symlink())
                    continue
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(cli.is_symlink())
                self.assertEqual(cli.resolve(), native)
                directory = native.parent
                while directory != image:
                    self.assertEqual(directory.stat().st_mode & 0o005, 0o005, str(directory))
                    directory = directory.parent
                self.assertEqual(native.stat().st_mode & 0o005, 0o005, str(native))
                runtime_user = {'user': 1000, 'group': 1000, 'extra_groups': []} if non_owner else {}
                self.assertEqual(subprocess.check_output([str(cli), '--version'], text=True,
                                                        **runtime_user).strip(), '0.1.1-test')

    def test_only_public_inputs_enter_the_image(self):
        allowed = {line[1:] for line in (ROOT / 'env/Dockerfile.dockerignore').read_text().splitlines() if line.startswith('!')}
        self.assertEqual(allowed, {'versions.env', 'env/', 'env/Dockerfile', 'env/tools/',
            'env/tools/os-packages.txt', 'env/tools/install-cluster-tools.sh',
            'env/tools/package.json', 'env/tools/package-lock.json',
            'env/files/', 'env/files/vault-client.py', 'env/files/keeper-client.py', 'env/files/vpn.sh', 'env/files/isolated-guidance.md',
            'env/files/cc-safety-net-install.py', 'env/files/cc-safety-net.patch', 'env/files/cc-safety-net-hashes.json'})

    def test_lock_matches_the_package_pins(self):
        want = json.loads((ROOT / 'env/tools/package.json').read_text())['dependencies']
        lock = json.loads((ROOT / 'env/tools/package-lock.json').read_text())['packages']
        self.assertEqual(lock['']['dependencies'], want)
        for name, version in want.items():
            package = lock[f'node_modules/{name}']
            if not version.startswith('github:'):
                self.assertEqual(package['version'], version, name)
            elif name == 'superpowers':
                self.assertEqual(package['version'], version.split('#v')[1])
                self.assertTrue(package['resolved'].startswith('git+ssh://git@github.com/obra/superpowers.git#'))
            else:
                self.assertTrue(package['resolved'].endswith(version.split('#')[1]), name)


if __name__ == '__main__':
    unittest.main()
