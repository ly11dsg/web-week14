import argparse
import json
import os
import threading
from datetime import datetime
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


ROOT = Path(__file__).resolve().parent
PUBLIC_FILES = {'/', '/index.html', '/about.html', '/guestbook.html',
                '/site.js', '/guestbook.js', '/style.css'}
DATA_LOCK = threading.Lock()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class CourseBoard:
    def __init__(self, base_url, public_key, book_id):
        self.url = base_url.rstrip('/') + '/rest/v1/guestbook'
        self.public_key = public_key
        self.book_id = book_id

    def request(self, method, message_id=None, payload=None):
        filters = {'book_id': 'eq.' + self.book_id}
        if message_id is not None:
            filters['id'] = 'eq.' + str(message_id)
        if method == 'GET':
            filters.update(select='id,name,message', order='id.desc', limit='50')
        url = self.url if method == 'POST' else self.url + '?' + urlencode(filters)
        headers = {'apikey': self.public_key}
        body = None
        if payload is not None:
            headers.update({'Content-Type': 'application/json', 'Prefer': 'return=representation'})
            body = json.dumps(payload).encode('utf-8')
        request = Request(url, data=body, headers=headers, method=method)
        with build_opener(NoRedirect()).open(request, timeout=12) as response:
            return json.load(response) if response.status != 204 else []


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
            self.run_board(self.read_messages, parse_qs(url.query).get('id', [None])[0])
        elif url.path in PUBLIC_FILES:
            super().do_GET()
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def read_messages(self, requested_id):
        with DATA_LOCK:
            data = self.read_data()
        client = self.headers.get('X-Board-Client', '')
        course = self.server.course_board
        if course:
            mine = {entry['id'] for entry in data['messages'] if entry['client'] == client}
            rows = course.request('GET', requested_id)
            self.send_json([{'id': row['id'], 'author': row['name'], 'content': row['message'],
                             'editable': row['id'] in mine} for row in rows])
            return
        results = []
        for entry in reversed(data['messages']):
            if requested_id is not None and str(entry['id']) != requested_id:
                continue
            public_entry = {key: entry[key] for key in ('id', 'author', 'content', 'time')}
            public_entry['editable'] = entry['client'] == client
            results.append(public_entry)
        self.send_json(results)

    def do_POST(self):
        self.run_board(self.change_message, 'create')

    def do_PUT(self):
        self.run_board(self.change_message, 'edit')

    def do_DELETE(self):
        self.run_board(self.change_message, 'delete')

    def run_board(self, action, *args):
        try:
            action(*args)
        except (URLError, TimeoutError, ValueError, KeyError, OSError):
            self.send_json({'error': '留言服务暂时无法访问。请确认本机文件或课程配置后重试。'},
                           HTTPStatus.BAD_GATEWAY)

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
            if action != 'create' and (type(message_id) is not int or message_id < 1):
                raise ValueError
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
            course = self.server.course_board
            if course:
                message_id = self.change_course_message(course, data, action, client, payload)
                if message_id is None:
                    self.send_json({'error': '找不到本人发布的这条留言。'}, HTTPStatus.NOT_FOUND)
                    return
            elif action == 'create':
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

    def change_course_message(self, course, data, action, client, payload):
        if action == 'create':
            rows = course.request('POST', payload={'book_id': course.book_id, 'name': payload['author'].strip(),
                                                   'message': payload['content'].strip()})
            if not rows:
                raise ValueError
            message_id = rows[0]['id']
            data['messages'].append({'id': message_id, 'client': client})
            return message_id

        message_id = payload['id']
        owned = next((entry for entry in data['messages']
                      if entry['id'] == message_id and entry['client'] == client), None)
        if owned is None:
            return None
        if action == 'edit':
            rows = course.request('PATCH', message_id, {'message': payload['content'].strip()})
            return message_id if rows else None
        course.request('DELETE', message_id)
        if course.request('GET', message_id):
            raise ValueError
        data['messages'].remove(owned)
        return message_id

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
    course_board = None
    config_path = ROOT / 'config.json'
    if config_path.exists():
        config = json.loads(config_path.read_text(encoding='utf-8-sig'))
        book_id = config.get('BOOK_ID', book_id)
        base_url = config.get('API_BASE_URL', '').strip()
        public_key = config.get('API_PUBLIC_KEY', '').strip()
        if public_key:
            address = urlsplit(base_url)
            if address.scheme != 'https' or not address.hostname or address.username or address.query or address.fragment:
                parser.error('课程 API_BASE_URL 需要使用正常的 HTTPS 地址。')
            course_board = CourseBoard(base_url, public_key, book_id)
    if not isinstance(book_id, str) or not book_id.strip():
        parser.error('BOOK_ID 必须是非空字符串。')
    file_id = ''.join(c if c.isalnum() or c in '-_' else '_' for c in book_id)[:64]
    with ThreadingHTTPServer(('127.0.0.1', args.port), Handler) as server:
        server.course_board = course_board
        server.data_file = ROOT / f'messages-{file_id}{"-course" if course_board else ""}.json'
        print('课程接口模式' if course_board else '本机留言模式', flush=True)
        print(f'打开 http://localhost:{args.port}/', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
