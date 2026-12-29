import os
import socket
import ssl
import stat
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.kscl import cert_sync as sync


class Certificates(unittest.TestCase):
    @patch.object(sync.grp, 'getgrnam', return_value=SimpleNamespace(gr_gid=456))
    def test_vendor_group_only_on_vendor_path(self, group):
        for mode in (0o2770, 0o2660):
            info = SimpleNamespace(st_uid=0, st_gid=456, st_mode=mode)
            sync.check_source_permissions(info, True)
            group.assert_called_with('kladmins')
            with self.assertRaises(ValueError):
                sync.check_source_permissions(info, False)
            for uid, gid, perms in [(1,456,mode), (0,123,mode), (0,456,mode | 2)]:
                with self.assertRaises(ValueError):
                    sync.check_source_permissions(SimpleNamespace(st_uid=uid, st_gid=gid, st_mode=perms), True)

    def test_source_symlinks_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(sync, 'check_source_permissions'):
            root = Path(tmp)
            (root / 'cert').mkdir()
            chain = root / 'cert' / 'chain'
            chain.write_bytes(b'public')
            self.assertEqual(sync.read_chain(chain), b'public')
            (root / 'link').symlink_to(chain)
            (root / 'parent').symlink_to(chain.parent)
            for path in [root/'link', root/'parent'/'chain']:
                with self.assertRaises(OSError):
                    sync.read_chain(path)

    def test_unsafe_paths(self):
        directory = SimpleNamespace(st_uid=0, st_mode=stat.S_IFDIR | 0o755)
        for kind, mode, uid, parent in (
                (stat.S_IFDIR, 0o775, 0, True), (stat.S_IFDIR, 0o755, 1, True),
                (stat.S_IFLNK, 0o755, 0, True), (stat.S_IFLNK, 0o644, 0, False),
                (stat.S_IFREG, 0o640, 1, False), (stat.S_IFREG, 0o642, 0, False),
                (stat.S_IFIFO, 0o600, 0, False)):
            unsafe = SimpleNamespace(st_uid=uid, st_mode=kind | mode)
            stats = [directory, unsafe] if parent else [directory, directory, unsafe]
            with self.subTest(kind=kind, mode=mode, uid=uid, parent=parent), \
                    patch.object(Path, 'lstat', side_effect=stats), self.assertRaises(ValueError):
                sync.check_path(sync.SOURCE)

    def test_tls_and_rotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            key = directory / 'key'
            cert = directory / 'cert'
            target = directory / 'server.pem'
            server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

            def generate(name):
                subprocess.run(['openssl', 'req', '-newkey', 'rsa:2048', '-nodes', '-x509', '-days', '1',
                                '-subj', '/CN=' + name, '-keyout', key, '-out', cert],
                               check=True, stderr=subprocess.DEVNULL)
                return cert.read_bytes()

            old = generate('old')
            new = generate('new')
            server.load_cert_chain(cert, key)
            target.write_bytes(old)
            original = target.stat().st_ino
            with self.assertRaises(ValueError):
                sync.verify(new + key.read_bytes())

            def connect(address, timeout):
                self.assertEqual(address, ('127.0.0.1', 13299))
                client, peer = socket.socketpair()
                client.settimeout(timeout)

                def serve():
                    try:
                        server.wrap_socket(peer, server_side=True).close()
                    except ssl.SSLError:
                        pass  # Expected when the client rejects the trust chain.

                thread = threading.Thread(target=serve)
                thread.start()
                self.addCleanup(thread.join)
                return client

            with patch.object(socket, 'create_connection', connect), \
                    patch.object(sync, 'read_chain', side_effect=[old, old + new, new, new, new]), \
                    patch.object(sync, 'check_path', lambda path: path.stat()), \
                    patch.object(sync.grp, 'getgrnam', return_value=SimpleNamespace(gr_gid=os.getgid())), \
                    patch.object(os, 'fchown') as chown:
                with self.assertRaises(ssl.SSLCertVerificationError):
                    sync.sync(cert, target)
                with self.assertRaisesRegex(ValueError, 'mismatch'):
                    sync.sync(cert, target)
                chown.assert_not_called()
                with patch.object(os, 'replace', side_effect=OSError), self.assertRaises(OSError):
                    sync.sync(cert, target)
                self.assertEqual(set(directory.iterdir()), {key, cert, target})
                self.assertEqual(target.stat().st_ino, original)
                self.assertEqual(target.read_bytes(), old)
                self.assertTrue(sync.sync(cert, target))
                chown.assert_called_with(unittest.mock.ANY, 0, os.getgid())
                self.assertEqual(target.read_bytes(), new)
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o640)
                self.assertNotEqual(target.stat().st_ino, original)
                self.assertFalse(sync.sync(cert, target))
