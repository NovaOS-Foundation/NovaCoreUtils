# SPDX-License-Identifier: MIT
"""Contrôle du paquet NovaOS, indépendant du verdict strict face à GNU."""
import subprocess
import unittest
from lot import EXE, REF, verify


class VersionTest(unittest.TestCase):
    def test_package_and_upstream(self):
        verify(REF, 'reference')
        env = dict(PATH='/nonexistent', LC_ALL='C', TZ='UTC0')
        reference = subprocess.run(['find', '--version'], executable=REF, env=env,
                                   capture_output=True, check=True)
        self.assertEqual(reference.stderr, b'')
        first, packager, upstream = reference.stdout.split(b'\n', 2)
        self.assertEqual(first, b'find (GNU findutils) 4.11.0')
        self.assertEqual(packager, b'Packaged by Homebrew')
        self.assertTrue(upstream.startswith(b'Copyright (C) 2026 Free Software Foundation, Inc.\n'))
        expected = (first + b'\nPackaged by NovaOS\n'
                    b'Copyright (C) 2026 NovaOS\n'
                    b'Written by Thierry Andreu-Ascensio with Codex\n\n'
                    b'GNU findutils (upstream)\n' + upstream)
        for name in ('find', 'mfind', str(EXE)):
            for flag in ('-version', '--version'):
                with self.subTest(name=name, flag=flag):
                    result = subprocess.run([name, flag], executable=EXE, env=env,
                                            capture_output=True, check=True)
                    self.assertEqual(result.stderr, b'')
                    self.assertEqual(result.stdout, expected)


if __name__ == '__main__':
    unittest.main()
