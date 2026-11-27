"""Testes de regras e integrações. Usa banco temporário, sem alterar os dados do usuário."""
import tempfile
import threading
import unittest
from pathlib import Path
from datetime import date
import app


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        app.DB = Path(cls.temp.name) / 'test.db'
        app.initialize()
        cls.servers = [app.ThreadingHTTPServer(('127.0.0.1',p),app.Handler) for p in (8766,8767)]
        for server in cls.servers:
            threading.Thread(target=server.serve_forever,daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        for server in cls.servers:
            server.shutdown()
            server.server_close()
        cls.temp.cleanup()

    def test_01_recurrence(self):
        self.assertTrue(app.occurs({'recurrence':'yearly','day':'2020-11-27'},'2026-11-27'))
        self.assertFalse(app.occurs({'recurrence':'once','day':'2020-11-27'},'2026-11-27'))

    def test_02_http_transformation_and_completed_filter(self):
        today = date.today().isoformat()
        with app.connection() as conn:
            conn.execute('INSERT INTO checks VALUES(1,?)',(today,))
        result = app.automate(force=True)
        self.assertTrue(result['ok'])
        self.assertEqual(result['count'],len(app.state()['tasks'])-1)
        with app.connection() as conn:
            self.assertIsNone(conn.execute('SELECT 1 FROM sent WHERE task_id=1').fetchone())
        # Sem force, itens já enviados não são enviados novamente.
        self.assertEqual(app.automate()['count'],0)

    def test_03_bearer_required(self):
        import urllib.request
        import urllib.error
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen('http://127.0.0.1:8766/events',timeout=3)
        self.assertEqual(error.exception.code,401)

    def test_04_unavailable_service_is_logged(self):
        import os
        os.environ['AGENDA_URL']='http://127.0.0.1:1/events'
        try:
            self.assertFalse(app.automate()['ok'])
            self.assertEqual(app.state()['logs'][0]['status'],'ERRO')
        finally:
            del os.environ['AGENDA_URL']


if __name__ == '__main__':
    unittest.main()
