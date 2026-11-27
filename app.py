"""RotinaFlow: painel local, SQLite e automação HTTP. Apenas biblioteca padrão."""
import json
import os
import secrets
import sqlite3
import threading
import time
import urllib.request
import urllib.error
import webbrowser
from datetime import datetime, date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent
# Variáveis do .env são lidas sem dependências; valores do ambiente têm prioridade.
if (ROOT / '.env').exists():
    for line in (ROOT / '.env').read_text(encoding='utf-8').splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            key, value = line.split('=', 1)
            os.environ.setdefault(key.strip(), value.strip())
DEMO = os.getenv('DEMO_MODE', 'true').lower() == 'true'
TOKEN = os.getenv('INTEGRATION_TOKEN') or secrets.token_urlsafe(24)
SESSION = secrets.token_urlsafe(24)
DB = ROOT / 'data' / 'rotina.db'
DB.parent.mkdir(exist_ok=True)
LOCK = threading.Lock()
GOOGLE_LOCK = threading.Lock()
AREAS = ['Faculdade', 'Estudos', 'Exercícios', 'Lembretes e atividades', 'Rotina']


@contextmanager
def connection():
    """Cada operação recebe sua conexão: servidor e agendador usam threads distintas."""
    conn = sqlite3.connect(DB, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def initialize():
    """Cria as tabelas e exemplos uma única vez. Conclusões pertencem a cada data."""
    with connection() as conn:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, title TEXT, area TEXT,
          start TEXT, end TEXT, day TEXT, recurrence TEXT, notes TEXT, url TEXT);
        CREATE TABLE IF NOT EXISTS checks(task_id INTEGER, day TEXT,
          PRIMARY KEY(task_id,day));
        CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY, created TEXT, status TEXT, message TEXT);
        CREATE TABLE IF NOT EXISTS sent(task_id INTEGER, day TEXT, PRIMARY KEY(task_id,day));
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS google_events(external_key TEXT PRIMARY KEY, task_id INTEGER UNIQUE);
        ''')
        if not conn.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
            today = date.today().isoformat()
            seeds = [
                ('Acordar e começar o dia','Rotina','06:00','06:00','','daily','Dados de demonstração.',''),
                ('Minha sessão de exercícios','Exercícios','06:00','07:00','','daily','Exemplo de horário; cadastre sua orientação e vídeo de referência.',''),
                ('Trabalho — manhã','Rotina','07:40','12:00','','daily','',''),
                ('Almoço','Rotina','12:00','12:40','','daily','',''),
                ('Python para automação · sessão de estudo','Estudos','12:40','13:00','','daily','Curso fictício. Substitua pelo seu curso e link.',''),
                ('Trabalho — tarde','Rotina','13:00','16:40','','daily','',''),
                ('Automação e Programabilidade em Redes','Faculdade','19:00','22:00','','daily','Estudo ou aula conforme sua agenda.',''),
                ('Rotina noturna: banho, jantar e descanso','Rotina','22:30','23:00','','daily','Horário ilustrativo, ajustável.',''),
                ('Revisar entrega do projeto final','Faculdade','18:00','18:20',today,'once','Prazo fictício para demonstração.',''),
                ('Reunião de planejamento · exemplo','Lembretes e atividades','17:00','17:30',today,'once','Compromisso fictício.',''),
                ('Aniversário de um amigo · exemplo','Lembretes e atividades','09:00','09:05',today,'yearly','Lembrete anual fictício.',''),
            ]
            conn.executemany('INSERT INTO tasks(title,area,start,end,day,recurrence,notes,url) VALUES(?,?,?,?,?,?,?,?)', seeds)
            conn.execute("INSERT INTO settings VALUES('seeded','1')")
            conn.execute("INSERT INTO settings VALUES('lunch','12')")


def log(status, message):
    with connection() as conn:
        conn.execute('INSERT INTO logs(created,status,message) VALUES(?,?,?)',
                     (datetime.now().isoformat(timespec='seconds'), status, message))


def occurs(task, day):
    """Diário, data única ou aniversário anual; datas são ISO para comparação segura."""
    return task['recurrence'] == 'daily' or task['day'] == day or (
        task['recurrence'] == 'yearly' and task['day'][5:] == day[5:])


def state():
    today = date.today().isoformat()
    with connection() as conn:
        tasks = [dict(row) for row in conn.execute('SELECT tasks.*, EXISTS(SELECT 1 FROM google_events g WHERE g.task_id=tasks.id) AS google FROM tasks ORDER BY start,id')]
        checks = [dict(row) for row in conn.execute('SELECT * FROM checks')]
        logs = [dict(row) for row in conn.execute('SELECT * FROM logs ORDER BY id DESC LIMIT 30')]
        lunch = conn.execute("SELECT value FROM settings WHERE key='lunch'").fetchone()[0]
    import google_calendar
    return dict(today=today, tasks=tasks, checks=checks, logs=logs, lunch=lunch, demo=DEMO,
                google_connected=google_calendar.token_path().exists())


def sync_google():
    """Atualiza somente cópias Google; preserva tarefas manuais e conclusões.

    A transação só começa depois de baixar e validar todas as páginas da API.
    Uma falha mantém a última cópia local disponível, sem apagar a agenda.
    """
    import google_calendar
    with GOOGLE_LOCK:
        try:
            events, begin, finish = google_calendar.fetch_events()
            calendar = os.getenv('GOOGLE_CALENDAR_ID', 'primary')
            keys = set()
            with connection() as conn:
                for event in events:
                    key = calendar + ':' + event['key']
                    keys.add(key)
                    row = conn.execute('SELECT task_id FROM google_events WHERE external_key=?',(key,)).fetchone()
                    values = (event['title'],'Lembretes e atividades',event['start'],event['end'],event['day'],'once',event['notes'],event['url'])
                    if row:
                        conn.execute('UPDATE tasks SET title=?,area=?,start=?,end=?,day=?,recurrence=?,notes=?,url=? WHERE id=?',values+(row[0],))
                    else:
                        cursor = conn.execute('INSERT INTO tasks(title,area,start,end,day,recurrence,notes,url) VALUES(?,?,?,?,?,?,?,?)', values)
                        conn.execute('INSERT INTO google_events VALUES(?,?)',(key,cursor.lastrowid))
                # Remove cancelados/retirados apenas dentro da janela e agenda consultadas.
                old = conn.execute('SELECT g.external_key,g.task_id FROM google_events g JOIN tasks t ON t.id=g.task_id WHERE t.day>=? AND t.day<?',(begin,finish)).fetchall()
                for key, task_id in old:
                    if key.startswith(calendar+':') and key not in keys:
                        for table,column in [('checks','task_id'),('sent','task_id'),('google_events','task_id'),('tasks','id')]:
                            conn.execute(f'DELETE FROM {table} WHERE {column}=?',(task_id,))
                conn.execute("INSERT OR REPLACE INTO settings VALUES('google_last_sync',?)",(datetime.now().isoformat(timespec='seconds'),))
            log('GOOGLE OK',f'{len(events)} segmento(s) de compromissos sincronizado(s) da agenda real.')
            return {'ok':True,'count':len(events)}
        except Exception as exc:
            # Exceções de SDK/HTTP podem conter tokens, URLs e eventos: não expor texto bruto.
            log('GOOGLE ERRO',f'Falha na sincronização ({type(exc).__name__}). Dados anteriores preservados.')
            return {'ok':False,'error':'Não foi possível sincronizar. Confira a autorização e GOOGLE_CALENDAR.md.'}


def request_json(url, payload=None):
    """Integração autenticada com timeout. Erros são tratados pelo chamador."""
    raw = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=raw, headers={
        'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=8) as response:
        return json.load(response)


def automate(force=False):
    """Agenda HTTP -> validação JSON -> filtro -> webhook HTTP -> auditoria SQLite.

    O botão de demonstração ignora o horário, mas nunca envia tarefas concluídas.
    O agendador envia tarefas no horário até 15 minutos depois; sem repetição diária.
    """
    with LOCK:
        try:
            source = os.getenv('AGENDA_URL', 'http://127.0.0.1:8766/events')
            target = os.getenv('NOTIFY_URL', 'http://127.0.0.1:8767/notify')
            data = request_json(source)
            if not isinstance(data, dict) or not isinstance(data.get('events'), list):
                raise ValueError('Agenda precisa retornar um objeto JSON com lista events.')
            today = date.today().isoformat()
            now = datetime.now().hour * 60 + datetime.now().minute
            count = 0
            for event in data['events']:
                if not isinstance(event, dict) or not all(k in event for k in ('id','title','start','day')):
                    raise ValueError('Evento sem id, title, start ou day.')
                if type(event['id']) is not int or not isinstance(event['title'], str):
                    raise ValueError('Tipos de evento inválidos.')
                moment = datetime.strptime(event['start'], '%H:%M')
                minutes = moment.hour * 60 + moment.minute
                if event['day'] != today or (not force and not 0 <= now - minutes <= 15):
                    continue
                with connection() as conn:
                    done = conn.execute('SELECT 1 FROM checks WHERE task_id=? AND day=?',(event['id'],today)).fetchone()
                    sent = conn.execute('SELECT 1 FROM sent WHERE task_id=? AND day=?',(event['id'],today)).fetchone()
                if done or (sent and not force):
                    continue
                payload = {'text': f"{event['start']} · {event['title']}", 'event_id': event['id'], 'day': today}
                answer = request_json(target, payload)
                if answer.get('ok') is not True:
                    raise ValueError('Destino não confirmou o recebimento.')
                with connection() as conn:
                    conn.execute('INSERT OR IGNORE INTO sent VALUES(?,?)',(event['id'],today))
                count += 1
            log('OK', f'{count} lembrete(s) enviado(s). ' + ('Disparo de demonstração.' if force else 'Agendamento automático.'))
            return {'ok': True, 'count': count}
        except (urllib.error.URLError, TimeoutError, ValueError, OSError, TypeError) as exc:
            # Não registrar URL/token: credenciais podem existir na configuração externa.
            log('ERRO', f'Falha de integração ({type(exc).__name__}). Será tentada novamente no próximo ciclo.')
            return {'ok': False, 'error': 'Falha na integração. Consulte o histórico e a configuração dos serviços.'}


def scheduler():
    """Polling autônomo enquanto app.py estiver em execução, sem bloquear a interface."""
    while True:
        import google_calendar
        if google_calendar.token_path().exists():
            sync_google()
        automate()
        time.sleep(60)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Evita registrar cabeçalhos ou dados pessoais no terminal.

    def reply(self, data, status=200):
        raw = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(raw)

    def authorized(self):
        return secrets.compare_digest(self.headers.get('Authorization',''), 'Bearer ' + TOKEN)

    def do_GET(self):
        # Serviços simulados são separados por porta e exigem autenticação Bearer.
        port = self.server.server_port
        if port == 8766 and self.path == '/events':
            if not self.authorized():
                return self.reply({'error':'Unauthorized'},401)
            today = date.today().isoformat()
            return self.reply({'events':[dict(t,day=today) for t in state()['tasks'] if occurs(t,today)]})
        if port != 8765:
            return self.reply({'error':'Not found'},404)
        if self.path == '/api/state':
            return self.reply(state())
        if self.path in ('/','/index.html','/app.js','/style.css'):
            name = 'index.html' if self.path == '/' else self.path[1:]
            raw = (ROOT / 'static' / name).read_bytes()
            if name == 'index.html':
                raw = raw.replace(b'__SESSION__',SESSION.encode())
            self.send_response(200)
            self.send_header('Content-Type', {'html':'text/html; charset=utf-8','js':'text/javascript; charset=utf-8','css':'text/css; charset=utf-8'}[name.split('.')[-1]])
            self.send_header('Content-Length',str(len(raw)))
            self.send_header('X-Content-Type-Options','nosniff')
            self.end_headers()
            self.wfile.write(raw)
            return
        self.reply({'error':'Not found'},404)

    def do_POST(self):
        port = self.server.server_port
        # A chave da sessão impede que outro site faça alterações por formulário.
        expected = self.authorized() if port == 8767 else secrets.compare_digest(self.headers.get('X-Session',''),SESSION)
        if not expected:
            return self.reply({'error':'Unauthorized'},401)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 65536:
                raise ValueError('Tamanho inválido.')
            data = json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise ValueError('Objeto JSON esperado.')
            if port == 8767 and self.path == '/notify':
                message = str(data.get('text',''))[:500]
                log('NOTIFICAÇÃO DEMO',message)
                return self.reply({'ok':True})
            if port != 8765:
                return self.reply({'error':'Not found'},404)
            if self.path == '/api/check':
                task_id = int(data['id'])
                with connection() as conn:
                    if not conn.execute('SELECT 1 FROM tasks WHERE id=?',(task_id,)).fetchone():
                        raise ValueError('Atividade inexistente.')
                    if data.get('done') is True:
                        conn.execute('INSERT OR IGNORE INTO checks VALUES(?,?)',(task_id,date.today().isoformat()))
                    else:
                        conn.execute('DELETE FROM checks WHERE task_id=? AND day=?',(task_id,date.today().isoformat()))
            elif self.path == '/api/task':
                with connection() as conn:
                    if data.get('id') and conn.execute('SELECT 1 FROM google_events WHERE task_id=?',(int(data['id']),)).fetchone():
                        raise ValueError('Edite este compromisso no Google Calendar e sincronize.')
                title = str(data.get('title','')).strip()
                area = data.get('area')
                recurrence = data.get('recurrence')
                if not title or len(title)>150 or area not in AREAS or recurrence not in ('daily','once','yearly'):
                    raise ValueError('Confira título, área e repetição.')
                start, end = data['start'], data['end']
                datetime.strptime(start,'%H:%M'); datetime.strptime(end,'%H:%M')
                if end < start:
                    raise ValueError('O fim deve ser depois do início.')
                day = data.get('day','')
                if recurrence != 'daily':
                    date.fromisoformat(day)
                url = str(data.get('url','')).strip()
                if url and not url.startswith(('https://','http://')):
                    raise ValueError('Use um link HTTP ou HTTPS.')
                values = (title,area,start,end,day,recurrence,str(data.get('notes',''))[:3000],url[:2000])
                with connection() as conn:
                    if data.get('id'):
                        conn.execute('UPDATE tasks SET title=?,area=?,start=?,end=?,day=?,recurrence=?,notes=?,url=? WHERE id=?',values+(int(data['id']),))
                    else:
                        conn.execute('INSERT INTO tasks(title,area,start,end,day,recurrence,notes,url) VALUES(?,?,?,?,?,?,?,?)',values)
            elif self.path == '/api/delete':
                with connection() as conn:
                    if conn.execute('SELECT 1 FROM google_events WHERE task_id=?',(int(data['id']),)).fetchone():
                        raise ValueError('Exclua este compromisso no Google Calendar e sincronize.')
                    for table, key in [('checks','task_id'),('sent','task_id'),('tasks','id')]:
                        conn.execute(f'DELETE FROM {table} WHERE {key}=?',(int(data['id']),))
            elif self.path == '/api/lunch':
                hour = str(data.get('hour'))
                if hour not in ('12','13'):
                    raise ValueError('Horário inválido.')
                times = {'12': [('07:40','12:00'),('12:00','12:40'),('12:40','13:00'),('13:00','16:40')],
                         '13': [('07:40','13:00'),('13:00','13:40'),('13:40','14:00'),('14:00','16:40')]}
                with connection() as conn:
                    for title, interval in zip(['Trabalho — manhã','Almoço','Python para automação · sessão de estudo','Trabalho — tarde'],times[hour]):
                        conn.execute('UPDATE tasks SET start=?,end=? WHERE title=?',(*interval,title))
                    conn.execute("UPDATE settings SET value=? WHERE key='lunch'",(hour,))
            elif self.path == '/api/run':
                return self.reply(automate(force=True))
            elif self.path == '/api/google-sync':
                return self.reply(sync_google())
            else:
                return self.reply({'error':'Not found'},404)
            self.reply({'ok':True})
        except (ValueError,KeyError,TypeError) as exc:
            self.reply({'error':str(exc)},400)


def main():
    initialize()
    if '--google-connect' in __import__('sys').argv:
        import google_calendar
        try:
            google_calendar.credentials(interactive=True)
            print('Google autorizado. Inicie o RotinaFlow normalmente para sincronizar.')
        except Exception as exc:
            # Mensagens próprias de configuração são seguras, erros do SDK ficam genéricos.
            print(str(exc) if isinstance(exc,RuntimeError) else 'Autorização falhou. Confira GOOGLE_CALENDAR.md e tente novamente.')
            raise SystemExit(1)
        return
    ports = [8765,8766,8767] if DEMO else [8765]
    servers = []
    try:
        for port in ports:
            servers.append(ThreadingHTTPServer(('127.0.0.1',port),Handler))
    except OSError:
        for server in servers:
            server.server_close()
        raise SystemExit('Porta ocupada. Feche outra execução do RotinaFlow e tente novamente.')
    for server in servers:
        threading.Thread(target=server.serve_forever,daemon=True).start()
    threading.Thread(target=scheduler,daemon=True).start()
    print('RotinaFlow: http://127.0.0.1:8765 | Ctrl+C para encerrar',flush=True)
    if '--no-browser' not in __import__('sys').argv:
        webbrowser.open('http://127.0.0.1:8765')
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        for server in servers:
            server.shutdown()


if __name__ == '__main__':
    main()
