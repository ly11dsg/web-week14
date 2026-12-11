import argparse
import json
import os
import threading
from datetime import datetime
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parent
PUBLIC_FILES = {'/', '/index.html', '/about.html', '/guestbook.html',
                '/site.js', '/guestbook.js', '/style.css'}
DATA_LOCK = threading.Lock()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def allowed_host(self):
        return self.headers.get('Host', '').split(':', 1)[0] in {'localhost', '127.0.0.1'}

    def send_json(self, value, status=HTTPStatus.OK):
        body = json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        if self.allowed_host() and urlsplit(self.path).path in PUBLIC_FILES:
            super().do_HEAD()
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def do_GET(self):
        url = urlsplit(self.path)
        if not self.allowed_host():
            self.send_error(HTTPStatus.FORBIDDEN)
        elif url.path == '/api/messages':
            self.read_messages(parse_qs(url.query).get('id', [None])[0])
        elif url.path in PUBLIC_FILES:
            super().do_GET()
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def read_messages(self, requested_id):
        with DATA_LOCK:
            data = self.read_data()
        client = self.headers.get('X-Board-Client', '')
        results = []
        for entry in reversed(data['messages']):
            if requested_id is not None and str(entry['id']) != requested_id:
                continue
            public_entry = {key: entry[key] for key in ('id', 'author', 'content', 'time')}
            public_entry['editable'] = entry['client'] == client
            results.append(public_entry)
        self.send_json(results)

    def do_POST(self):
        self.change_message('create')

    def do_PUT(self):
        self.change_message('edit')

    def do_DELETE(self):
        self.change_message('delete')

    def change_message(self, action):
        if not self.allowed_host() or urlsplit(self.path).path != '/api/messages':
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        client = self.headers.get('X-Board-Client', '')
        if len(client) != 36 or any(c not in '0123456789abcdef-' for c in client):
            self.send_json({'error': '请刷新页面后重试。'}, HTTPStatus.BAD_REQUEST)
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if self.headers.get_content_type() != 'application/json' or not 0 < size <= 4096:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            message_id = payload.get('id')
            if action != 'delete':
                author = payload['author'].strip()
                content = payload['content'].strip()
                if not 1 <= len(author) <= 40 or not 1 <= len(content) <= 300:
                    raise ValueError
        except (AttributeError, ValueError, KeyError, TypeError):
            self.send_json({'error': '请检查姓名、留言内容或编号。'}, HTTPStatus.BAD_REQUEST)
            return

        with DATA_LOCK:
            data = self.read_data()
            if action == 'create':
                message_id = data['next_id']
                data['next_id'] += 1
                data['messages'].append({'id': message_id, 'author': author, 'content': content,
                                         'time': datetime.now().strftime('%Y-%m-%d %H:%M'), 'client': client})
            else:
                entry = next((item for item in data['messages'] if item['id'] == message_id), None)
                if entry is None or entry['client'] != client:
                    self.send_json({'error': '找不到本人发布的这条留言。'}, HTTPStatus.NOT_FOUND)
                    return
                if action == 'edit':
                    entry.update(author=author, content=content)
                else:
                    data['messages'].remove(entry)
            target = self.server.data_file
            temporary = target.with_suffix('.tmp')
            temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
            os.replace(temporary, target)
        self.send_json({'id': message_id}, HTTPStatus.CREATED if action == 'create' else HTTPStatus.OK)

    def read_data(self):
        target = self.server.data_file
        if target.exists():
            return json.loads(target.read_text(encoding='utf-8'))
        return {'next_id': 1, 'messages': []}


def main():
    parser = argparse.ArgumentParser(description='启动本机留言板')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    book_id = 'song-junwei'
    config_path = ROOT / 'config.json'
    if config_path.exists():
        config = json.loads(config_path.read_text(encoding='utf-8-sig'))
        book_id = config.get('BOOK_ID', book_id)
    if not isinstance(book_id, str) or not book_id.strip():
        parser.error('BOOK_ID 必须是非空字符串。')
    file_id = ''.join(c if c.isalnum() or c in '-_' else '_' for c in book_id)[:64]
    with ThreadingHTTPServer(('127.0.0.1', args.port), Handler) as server:
        server.data_file = ROOT / f'messages-{file_id}.json'
        print(f'打开 http://localhost:{args.port}/', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
