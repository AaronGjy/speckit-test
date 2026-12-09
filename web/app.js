let currentConversation = null;
let activeMessageId = null;
let controller = null;

const messagesEl = document.getElementById('messages');
const errorEl = document.getElementById('error');
const inputEl = document.getElementById('input');
const sendBtn = document.getElementById('send');
const stopBtn = document.getElementById('stop');
const conversationsEl = document.getElementById('conversations');

async function jsonRequest(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error((await response.json()).message || '请求失败');
  return response.json();
}

async function loadConversations() {
  const conversations = await jsonRequest('/api/conversations');
  conversationsEl.innerHTML = '';
  for (const c of conversations) {
    const item = document.createElement('div');
    item.className = 'conversation';
    item.textContent = c.title;
    item.onclick = () => selectConversation(c.id);
    conversationsEl.appendChild(item);
  }
}

async function selectConversation(id) {
  currentConversation = id;
  messagesEl.innerHTML = '';
  const items = await jsonRequest(`/api/conversations/${id}/messages`);
  for (const m of items) appendMessage(m.role, m.content, m.status);
}

function appendMessage(role, text, status = 'complete') {
  const el = document.createElement('div');
  el.className = `msg ${role}`;
  el.textContent = `${role === 'user' ? '你' : '助手'}${status !== 'complete' ? ` (${status})` : ''}: ${text}`;
  messagesEl.appendChild(el);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return el;
}

document.getElementById('new-conversation').onclick = async () => {
  const created = await jsonRequest('/api/conversations', { method: 'POST' });
  await loadConversations();
  await selectConversation(created.id);
};

async function send() {
  const content = inputEl.value.trim();
  if (!content) return;
  if (!currentConversation) {
    const created = await jsonRequest('/api/conversations', { method: 'POST' });
    currentConversation = created.id;
    await loadConversations();
  }

  errorEl.textContent = '';
  inputEl.value = '';
  appendMessage('user', content);
  const assistantEl = appendMessage('assistant', '', 'streaming');
  controller = new AbortController();
  sendBtn.disabled = true;
  stopBtn.disabled = false;

  try {
    const response = await fetch(`/api/conversations/${currentConversation}/messages`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content }),
      signal: controller.signal,
    });
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split('\n\n');
      buffer = blocks.pop() || '';
      for (const block of blocks) {
        const eventLine = block.split('\n').find(l => l.startsWith('event:'));
        const dataLine = block.split('\n').find(l => l.startsWith('data:'));
        if (!eventLine || !dataLine) continue;
        const event = eventLine.slice(6).trim();
        const data = JSON.parse(dataLine.slice(5).trim());
        if (event === 'delta') assistantEl.textContent += data.text;
        else if (event === 'done') activeMessageId = data.message_id;
        else if (event === 'notice') errorEl.textContent = data.text;
        else if (event === 'interrupted') {
          assistantEl.textContent += ' (已中断)';
          activeMessageId = data.message_id;
        } else if (event === 'error') {
          errorEl.textContent = data.message;
        }
      }
    }
  } catch (err) {
    errorEl.textContent = '连接中断，请重试';
  } finally {
    sendBtn.disabled = false;
    stopBtn.disabled = true;
    controller = null;
    await loadConversations();
  }
}

sendBtn.onclick = send;
inputEl.addEventListener('keydown', e => { if (e.key === 'Enter') send(); });
stopBtn.onclick = async () => {
  if (activeMessageId) await jsonRequest(`/api/messages/${activeMessageId}/stop`, { method: 'POST' });
  if (controller) controller.abort();
};

loadConversations();
