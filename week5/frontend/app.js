let notesState = {
  items: [],
  total: 0,
  page: 1,
  pageSize: 5,
  q: '',
  sort: 'created_desc',
  activeTag: null,
};

let actionFilter = 'all';

async function fetchJSON(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(await res.text());
  if (res.status === 204) return null;
  return res.json();
}

function renderNotesList() {
  const list = document.getElementById('notes');
  const meta = document.getElementById('notes-meta');
  const pageLabel = document.getElementById('notes-page-label');
  list.innerHTML = '';

  const totalPages = Math.max(1, Math.ceil(notesState.total / notesState.pageSize));
  meta.textContent = `Showing ${notesState.items.length} of ${notesState.total} notes` +
    (notesState.activeTag ? ` (filtered by #${notesState.activeTag})` : '');
  pageLabel.textContent = `Page ${notesState.page} of ${totalPages}`;
  document.getElementById('notes-prev').disabled = notesState.page <= 1;
  document.getElementById('notes-next').disabled = notesState.page >= totalPages;

  for (const n of notesState.items) {
    const li = document.createElement('li');
    const textSpan = document.createElement('span');
    const tagChips = (n.tags || []).map((t) => `#${t.name}`).join(' ');
    textSpan.textContent = `${n.title}: ${n.content}${tagChips ? ' [' + tagChips + ']' : ''} `;
    li.appendChild(textSpan);

    const editBtn = document.createElement('button');
    editBtn.textContent = 'Edit';
    editBtn.onclick = async () => {
      const newTitle = window.prompt('Edit title:', n.title);
      if (newTitle === null) return;
      const newContent = window.prompt('Edit content:', n.content);
      if (newContent === null) return;

      // Task 3: Optimistic UI update with rollback on error
      const prevSnapshot = { ...n };
      n.title = newTitle;
      n.content = newContent;
      renderNotesList();
      try {
        await fetchJSON(`/notes/${n.id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ title: newTitle, content: newContent }),
        });
        await loadNotes();
      } catch (err) {
        Object.assign(n, prevSnapshot);
        renderNotesList();
        alert(`Update failed (rolled back): ${err.message}`);
      }
    };
    li.appendChild(editBtn);

    const extractBtn = document.createElement('button');
    extractBtn.textContent = 'Extract & Apply';
    extractBtn.onclick = async () => {
      await fetchJSON(`/notes/${n.id}/extract?apply=true`, { method: 'POST' });
      await Promise.all([loadNotes(), loadTags(), loadActions()]);
    };
    li.appendChild(extractBtn);

    const delBtn = document.createElement('button');
    delBtn.textContent = 'Delete';
    delBtn.onclick = async () => {
      // Task 3: Optimistic delete with rollback on failure
      const prevItems = [...notesState.items];
      const prevTotal = notesState.total;
      notesState.items = notesState.items.filter((item) => item.id !== n.id);
      notesState.total = Math.max(0, notesState.total - 1);
      renderNotesList();
      try {
        await fetchJSON(`/notes/${n.id}`, { method: 'DELETE' });
        await loadNotes();
      } catch (err) {
        notesState.items = prevItems;
        notesState.total = prevTotal;
        renderNotesList();
        alert(`Delete failed (rolled back): ${err.message}`);
      }
    };
    li.appendChild(delBtn);

    list.appendChild(li);
  }
}

async function loadNotes() {
  if (notesState.activeTag) {
    const tagged = await fetchJSON(`/notes/?tag=${encodeURIComponent(notesState.activeTag)}`);
    notesState.items = tagged;
    notesState.total = tagged.length;
    notesState.page = 1;
    renderNotesList();
    return;
  }

  const params = new URLSearchParams({
    page: String(notesState.page),
    page_size: String(notesState.pageSize),
    sort: notesState.sort,
  });
  if (notesState.q.trim()) params.set('q', notesState.q.trim());

  const data = await fetchJSON(`/notes/search/?${params.toString()}`);
  notesState.items = data.items;
  notesState.total = data.total;
  notesState.page = data.page;
  renderNotesList();
}

async function loadTags() {
  const bar = document.getElementById('tag-filter-bar');
  bar.innerHTML = '';
  const tags = await fetchJSON('/tags/');
  if (!tags.length) return;

  const allBtn = document.createElement('button');
  allBtn.type = 'button';
  allBtn.textContent = 'All Tags';
  allBtn.onclick = () => {
    notesState.activeTag = null;
    loadNotes();
  };
  bar.appendChild(allBtn);

  for (const t of tags) {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.textContent = `#${t.name}`;
    chip.onclick = () => {
      notesState.activeTag = t.name;
      loadNotes();
    };
    bar.appendChild(chip);
  }
}

async function loadActions() {
  const list = document.getElementById('actions');
  list.innerHTML = '';
  const url = actionFilter === 'all' ? '/action-items/' : `/action-items/?completed=${actionFilter}`;
  const items = await fetchJSON(url);
  for (const a of items) {
    const li = document.createElement('li');
    if (!a.completed) {
      const cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.className = 'bulk-select';
      cb.value = String(a.id);
      li.appendChild(cb);
    }
    const span = document.createElement('span');
    span.textContent = ` ${a.description} [${a.completed ? 'done' : 'open'}] `;
    li.appendChild(span);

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
    notesState.page = 1;
    await loadNotes();
  });

  document.getElementById('note-search-form').addEventListener('submit', (e) => {
    e.preventDefault();
    notesState.activeTag = null;
    notesState.q = document.getElementById('note-search-input').value;
    notesState.sort = document.getElementById('note-sort').value;
    notesState.page = 1;
    loadNotes();
  });

  document.getElementById('note-search-clear').addEventListener('click', () => {
    document.getElementById('note-search-input').value = '';
    notesState.q = '';
    notesState.activeTag = null;
    notesState.page = 1;
    loadNotes();
  });

  document.getElementById('notes-prev').addEventListener('click', () => {
    if (notesState.page > 1) {
      notesState.page -= 1;
      loadNotes();
    }
  });

  document.getElementById('notes-next').addEventListener('click', () => {
    notesState.page += 1;
    loadNotes();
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

  document.querySelectorAll('#action-controls button[data-filter]').forEach((btn) => {
    btn.addEventListener('click', () => {
      actionFilter = btn.getAttribute('data-filter');
      loadActions();
    });
  });

  document.getElementById('bulk-complete-btn').addEventListener('click', async () => {
    const ids = Array.from(document.querySelectorAll('.bulk-select:checked')).map((el) =>
      Number(el.value)
    );
    if (!ids.length) return;
    await fetchJSON('/action-items/bulk-complete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ids }),
    });
    loadActions();
  });

  loadNotes();
  loadTags();
  loadActions();
});
