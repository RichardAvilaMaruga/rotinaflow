"""Integração real com Google Calendar, com OAuth de aplicativo desktop.

O login é iniciado explicitamente pelo usuário. O agendador nunca abre login.
As dependências opcionais são importadas apenas quando a integração é usada.
"""
import json
import os
from datetime import datetime, timedelta, time
from pathlib import Path

SCOPE = 'https://www.googleapis.com/auth/calendar.events.readonly'
ROOT = Path(__file__).resolve().parent


def token_path():
    return ROOT / 'data' / 'google_token.json'


def credentials(interactive=False):
    """Reutiliza token local, renova quando necessário e nunca registra o segredo."""
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        raise RuntimeError('Instale as dependências: python -m pip install -r requirements.txt') from None
    token = token_path()
    creds = Credentials.from_authorized_user_file(str(token), [SCOPE]) if token.exists() else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not interactive:
            raise RuntimeError('Google desconectado. Execute python app.py --google-connect.')
        client = Path(os.getenv('GOOGLE_CREDENTIALS_FILE', str(ROOT / 'credentials.json')))
        if not client.is_file():
            raise RuntimeError('Falta credentials.json. Consulte GOOGLE_CALENDAR.md.')
        flow = InstalledAppFlow.from_client_secrets_file(str(client), [SCOPE])
        creds = flow.run_local_server(host='127.0.0.1', port=0, timeout_seconds=180,
                                      authorization_prompt_message='Autorize o RotinaFlow no navegador aberto.',
                                      success_message='RotinaFlow autorizado. Pode fechar esta aba.')
    token.parent.mkdir(exist_ok=True)
    temporary = token.with_suffix('.tmp')
    temporary.write_text(creds.to_json(), encoding='utf-8')
    temporary.replace(token)
    return creds


def fetch_events():
    """Busca uma janela completa e paginada; falha antes de substituir dados locais."""
    from google.auth.transport.requests import AuthorizedSession
    from zoneinfo import ZoneInfo
    zone = ZoneInfo(os.getenv('GOOGLE_TIMEZONE', 'America/Sao_Paulo'))
    begin = datetime.combine(datetime.now(zone).date(), time.min, zone)
    finish = begin + timedelta(days=8)
    from urllib.parse import quote
    calendar = os.getenv('GOOGLE_CALENDAR_ID', 'primary')
    url = 'https://www.googleapis.com/calendar/v3/calendars/' + quote(calendar, safe='') + '/events'
    params = dict(timeMin=begin.isoformat(), timeMax=finish.isoformat(), singleEvents='true',
                  orderBy='startTime', timeZone=str(zone), maxResults=250)
    events = []
    with AuthorizedSession(credentials()) as session:
        while True:
            response = session.get(url, params=params, timeout=15)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload.get('items'), list):
                raise ValueError('Resposta de agenda inválida.')
            events.extend(payload['items'])
            page = payload.get('nextPageToken')
            if not page:
                break
            params['pageToken'] = page
    return normalize(events, begin, finish), begin.date().isoformat(), finish.date().isoformat()


def normalize(events, begin, finish):
    """Converte JSON Google em tarefas locais, expandindo eventos de vários dias.

    O fim de eventos de dia inteiro é exclusivo no Google. Cada segmento tem
    chave estável (ID do evento + data), preservando checkboxes após sincronizar.
    """
    result = []
    for event in events:
        if event.get('status') == 'cancelled':
            continue
        if not event.get('id') or not event.get('start') or not event.get('end'):
            raise ValueError('Evento sem identificação ou horários.')
        def parse(value):
            if 'dateTime' in value:
                parsed = datetime.fromisoformat(value['dateTime'].replace('Z', '+00:00'))
                if parsed.tzinfo is None:
                    raise ValueError('Evento sem fuso horário.')
                return parsed.astimezone(begin.tzinfo)
            return datetime.combine(datetime.fromisoformat(value['date']).date(), time.min, begin.tzinfo)
        start, end = parse(event['start']), parse(event['end'])
        if end <= start:
            raise ValueError('Evento com intervalo inválido.')
        cursor = max(start.date(), begin.date())
        while cursor < finish.date():
            day_start = datetime.combine(cursor, time.min, begin.tzinfo)
            if day_start >= end:
                break
            day_end = day_start + timedelta(days=1)
            segment_start, segment_end = max(start, day_start), min(end, day_end)
            if segment_end > segment_start:
                link = event.get('htmlLink', '')
                if not link.startswith('https://'):
                    link = ''
                result.append(dict(key=event['id'] + '/' + cursor.isoformat(),
                    title=event.get('summary', 'Compromisso sem título')[:150],
                    start=segment_start.strftime('%H:%M'),
                    end='23:59' if segment_end == day_end else segment_end.strftime('%H:%M'),
                    day=cursor.isoformat(), notes=('Importado do Google Calendar. ' +
                    ('Dia inteiro. ' if 'date' in event['start'] else '') + event.get('description', ''))[:3000], url=link))
            cursor += timedelta(days=1)
    return result
