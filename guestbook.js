const board = document.querySelector('#board');
const onlineNote = document.querySelector('#online-note');
const useServer = location.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(location.hostname);
const browserBoardKey = 'web-week14-browser-messages';

onlineNote.hidden = useServer;
board.hidden = false;
startBoard();

function browserRequest(method, { id, body }) {
  function changeBoard() {
    let data;
    try {
      data = JSON.parse(localStorage.getItem(browserBoardKey)) ?? { nextId: 1, messages: [] };
    } catch {
      throw new Error('无法读取浏览器中的留言，请检查网站的存储权限。');
    }
    if (method === 'GET') {
      const entries = id === undefined ? data.messages : data.messages.filter(entry => entry.id === Number(id));
      return entries.map(entry => ({ ...entry, editable: true }));
    }

    let entryId = body.id;
    if (method === 'POST') {
      entryId = data.nextId++;
      data.messages.unshift({ id: entryId, author: body.author, content: body.content,
        time: new Date().toLocaleString('zh-CN', { hour12: false }) });
    } else {
      const index = data.messages.findIndex(entry => entry.id === entryId);
      if (index === -1) throw new Error('找不到这条留言，请刷新列表后再试。');
      if (method === 'PUT') data.messages[index].content = body.content;
      if (method === 'DELETE') data.messages.splice(index, 1);
    }
    try {
      localStorage.setItem(browserBoardKey, JSON.stringify(data));
    } catch {
      throw new Error('浏览器无法保存留言，请检查网站的存储权限或可用空间。');
    }
    return { id: entryId };
  }

  if (method !== 'GET' && navigator.locks) {
    return navigator.locks.request(browserBoardKey, changeBoard);
  }
  return changeBoard();
}

function startBoard() {
  const form = document.querySelector('#message-form');
  const author = document.querySelector('#author');
  const content = document.querySelector('#message');
  const status = document.querySelector('#status');
  const messages = document.querySelector('#messages');
  const listStatus = document.querySelector('#list-status');
  const save = document.querySelector('#save-button');
  const cancel = document.querySelector('#cancel-button');
  const search = document.querySelector('#message-id');
  let editingId = null;
  let listRequest = 0;

  async function request(method = 'GET', options = {}) {
    if (!useServer) return browserRequest(method, options);

    let client = localStorage.getItem('week14-board-client');
    if (!client) {
      client = crypto.randomUUID();
      localStorage.setItem('week14-board-client', client);
    }
    const { id, body } = options;
    const path = id === undefined ? '/api/messages' : '/api/messages?id=' + encodeURIComponent(id);
    const headers = { 'X-Board-Client': client };
    if (body) headers['Content-Type'] = 'application/json';
    const response = await fetch(path, { method, headers, body: JSON.stringify(body) });
    if (!response.headers.get('content-type')?.includes('application/json')) {
      throw new Error('请先用 python server.py 启动本机留言服务。');
    }
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    return result;
  }

  function setEditing(entry) {
    editingId = entry?.id ?? null;
    document.querySelector('#form-title').textContent = entry ? '修改留言 #' + entry.id : '写留言';
    author.value = entry?.author ?? author.defaultValue;
    author.readOnly = Boolean(entry);
    content.value = entry?.content ?? '';
    save.textContent = entry ? '保存修改' : '发布留言';
    cancel.hidden = !entry;
    if (entry) content.focus();
  }

  function addEntry(entry) {
    const item = document.createElement('li');
    item.className = 'entry';
    const meta = document.createElement('p');
    meta.className = 'entry-meta';
    meta.textContent = '#' + entry.id + ' · ' + entry.author + (entry.time ? ' · ' + entry.time : '');
    const body = document.createElement('p');
    body.textContent = entry.content;
    item.append(meta, body);

    if (entry.editable) {
      const edit = document.createElement('button');
      edit.type = 'button';
      edit.textContent = '修改';
      edit.addEventListener('click', () => setEditing(entry));
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = '删除';
      remove.addEventListener('click', () => removeEntry(entry.id, remove));
      item.append(edit, remove);
    }
    messages.append(item);
  }

  async function showMessages(id) {
    const current = ++listRequest;
    try {
      const entries = await request('GET', { id });
      if (current !== listRequest) return;
      messages.replaceChildren();
      if (id !== undefined) {
        listStatus.textContent = entries.length ? '查询结果：留言 #' + id : '编号 #' + id + ' 的查询结果：[]';
      } else {
        listStatus.textContent = entries.length ? '共 ' + entries.length + ' 条留言' : '还没有留言。';
      }
      entries.forEach(addEntry);
    } catch (error) {
      if (current === listRequest) listStatus.textContent = error.message;
    }
  }

  async function removeEntry(id, button) {
    if (!window.confirm('确定删除留言 #' + id + ' 吗？')) return;
    button.disabled = true;
    try {
      await request('DELETE', { body: { id } });
      if (editingId === id) setEditing(null);
      status.textContent = '已删除留言 #' + id + '。';
      await showMessages();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  }

  form.addEventListener('submit', async event => {
    event.preventDefault();
    const body = { id: editingId, author: author.value.trim(), content: content.value.trim() };
    if (!body.author || !body.content) {
      status.textContent = '请填写姓名和留言内容。';
      return;
    }
    save.disabled = true;
    cancel.disabled = true;
    try {
      const result = await request(editingId === null ? 'POST' : 'PUT', { body });
      status.textContent = (editingId === null ? '发布成功，留言编号 #' : '已修改留言 #') + result.id + '。';
      setEditing(null);
      await showMessages();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      save.disabled = false;
      cancel.disabled = false;
    }
  });

  cancel.addEventListener('click', () => setEditing(null));
  document.querySelector('#show-all').addEventListener('click', () => {
    search.value = '';
    showMessages();
  });
  document.querySelector('#search-form').addEventListener('submit', event => {
    event.preventDefault();
    showMessages(search.value);
  });
  showMessages();
}
