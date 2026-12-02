async function fetchJSON(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(await res.text());
  if (res.status === 204) return null;
  return res.json();
}

async function loadNotes(query = '') {
  const list = document.getElementById('notes');
  list.innerHTML = '';
  const url = query.trim()
    ? `/notes/search/?q=${encodeURIComponent(query.trim())}`
    : '/notes/';
  const notes = await fetchJSON(url);
  for (const n of notes) {
    const li = document.createElement('li');
    const textSpan = document.createElement('span');
    textSpan.textContent = `${n.title}: ${n.content} `;
    li.appendChild(textSpan);

    const editBtn = document.createElement('button');
    editBtn.textContent = 'Edit';
    editBtn.onclick = async () => {
      const newTitle = window.prompt('Edit title:', n.title);
      if (newTitle === null) return;
      const newContent = window.prompt('Edit content:', n.content);
      if (newContent === null) return;
      await fetchJSON(`/notes/${n.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: newTitle, content: newContent }),
      });
      loadNotes(document.getElementById('note-search-input').value);
    };
    li.appendChild(editBtn);

    const extractBtn = document.createElement('button');
    extractBtn.textContent = 'Extract';
    extractBtn.onclick = async () => {
      await fetchJSON(`/notes/${n.id}/extract`, { method: 'POST' });
      loadActions();
    };
    li.appendChild(extractBtn);

    const delBtn = document.createElement('button');
    delBtn.textContent = 'Delete';
    delBtn.onclick = async () => {
      await fetchJSON(`/notes/${n.id}`, { method: 'DELETE' });
      loadNotes(document.getElementById('note-search-input').value);
    };
    li.appendChild(delBtn);

    list.appendChild(li);
  }
}

async function loadActions() {
  const list = document.getElementById('actions');
  list.innerHTML = '';
  const items = await fetchJSON('/action-items/');
  for (const a of items) {
    const li = document.createElement('li');
    li.textContent = `${a.description} [${a.completed ? 'done' : 'open'}] `;
    if (!a.completed) {
      const btn = document.createElement('button');
      btn.textContent = 'Complete';
      btn.onclick = async () => {
        await fetchJSON(`/action-items/${a.id}/complete`, { method: 'PUT' });
        loadActions();
      };
      li.appendChild(btn);
    }
    list.appendChild(li);
  }
}

window.addEventListener('DOMContentLoaded', () => {
  document.getElementById('note-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = document.getElementById('note-title').value;
    const content = document.getElementById('note-content').value;
    await fetchJSON('/notes/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, content }),
    });
    e.target.reset();
    loadNotes(document.getElementById('note-search-input').value);
  });

  document.getElementById('note-search-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const query = document.getElementById('note-search-input').value;
    loadNotes(query);
  });

  document.getElementById('note-search-clear').addEventListener('click', () => {
    document.getElementById('note-search-input').value = '';
    loadNotes('');
  });

  document.getElementById('action-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const description = document.getElementById('action-desc').value;
    await fetchJSON('/action-items/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ description }),
    });
    e.target.reset();
    loadActions();
  });

  loadNotes();
  loadActions();
});
