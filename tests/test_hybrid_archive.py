import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/kscl'))
from src.kscl import archive


class ArchiveLimits(unittest.TestCase):
    def test_low_disk(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(archive, 'MIN_FREE', 2**62):
            path = Path(directory) / 'events.db'
            with self.assertRaisesRegex(RuntimeError, 'low disk'):
                archive.check_space(path)
            self.assertFalse(path.exists())

    @patch.object(archive.kscl, 'event_query', return_value=None)
    @patch.object(archive.kscl, 'records')
    def test_limits_and_rollback(self, records, query):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'events.db'
            db = sqlite3.connect(path)
            self.addCleanup(db.close)
            row = dict(event_type='example', rise_time='1970-01-01T00:03:00Z', GNRL_EA_SEVERITY=3)
            records.return_value = [dict(row, event_db_id=i) for i in range(6)]
            with patch.object(archive, 'MAX_ROWS', 3):
                self.assertEqual(archive.batch(db, None, 1800, '', 100)['stored'], 3)
            records.return_value = [dict(row, event_db_id=7, rise_time='1970-01-01T00:06:00Z', event_type='x'*65536)]
            with patch.object(archive, 'MAX_BYTES', 32768), self.assertRaisesRegex(sqlite3.OperationalError, 'full'):
                archive.batch(db, None, 1800, '', 100)
            self.assertLessEqual(path.stat().st_size, 32768)
            self.assertEqual(db.execute('SELECT through FROM progress').fetchone(), (300,))
            self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone(), (3,))
