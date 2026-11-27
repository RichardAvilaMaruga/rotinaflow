"""Testes offline: verificam transformação e persistência, sem acesso à conta Google."""
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from pathlib import Path
import app
import google_calendar as google


class GoogleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original = app.DB
        app.DB = Path(self.temp.name) / 'test.db'
        app.initialize()
        self.begin = datetime(2026,11,27,tzinfo=timezone.utc)
        self.finish = datetime(2026,12,5,tzinfo=timezone.utc)

    def tearDown(self):
        app.DB = self.original
        self.temp.cleanup()

    def test_all_day_exclusive_end_and_cancelled(self):
        events = [{'id':'a','start':{'date':'2026-11-27'},'end':{'date':'2026-11-29'}},
                  {'id':'cancel','status':'cancelled'}]
        rows = google.normalize(events,self.begin,self.finish)
        self.assertEqual([r['day'] for r in rows],['2026-11-27','2026-11-28'])
        self.assertEqual(rows[0]['end'],'23:59')

    def test_timezone_conversion(self):
        rows=google.normalize([{'id':'b','summary':'Teste','start':{'dateTime':'2026-11-27T10:00:00-03:00'},'end':{'dateTime':'2026-11-27T11:00:00-03:00'}}],self.begin,self.finish)
        self.assertEqual(rows[0]['start'],'13:00')

    def test_upsert_preserves_check_and_removal_preserves_manual(self):
        event=dict(key='a/2026-11-27',title='Teste',start='10:00',end='11:00',day='2026-11-27',notes='',url='')
        with patch.object(google,'fetch_events',return_value=([event],'2026-11-27','2026-12-05')):
            self.assertTrue(app.sync_google()['ok'])
            with app.connection() as conn:
                task_id=conn.execute('SELECT task_id FROM google_events').fetchone()[0]
                conn.execute('INSERT INTO checks VALUES(?,?)',(task_id,'2026-11-27'))
            self.assertTrue(app.sync_google()['ok'])
        with app.connection() as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM google_events').fetchone()[0],1)
            self.assertIsNotNone(conn.execute('SELECT 1 FROM checks WHERE task_id=?',(task_id,)).fetchone())
        with patch.object(google,'fetch_events',side_effect=TimeoutError):
            self.assertFalse(app.sync_google()['ok'])
        with app.connection() as conn:
            self.assertIsNotNone(conn.execute('SELECT 1 FROM tasks WHERE id=?',(task_id,)).fetchone())
        with patch.object(google,'fetch_events',return_value=([],'2026-11-27','2026-12-05')):
            self.assertTrue(app.sync_google()['ok'])
        with app.connection() as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM google_events').fetchone()[0],0)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM tasks').fetchone()[0],11)


if __name__=='__main__':
    unittest.main()
