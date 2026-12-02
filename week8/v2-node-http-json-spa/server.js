import http from 'node:http';
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.join(__dirname, 'public');
const VALID_PRIORITIES = new Set(['low', 'medium', 'high']);
const VALID_STATUSES = new Set(['open', 'done']);

async function readStore(dataFile) {
  try {
    const raw = await readFile(dataFile, 'utf8');
    return JSON.parse(raw);
  } catch (err) {
    if (err.code === 'ENOENT') return { nextId: 1, tasks: [] };
    throw err;
  }
}

async function writeStore(dataFile, store) {
  await mkdir(path.dirname(dataFile), { recursive: true });
  const tmpFile = `${dataFile}.tmp`;
  await writeFile(tmpFile, JSON.stringify(store, null, 2), 'utf8');
  await rename(tmpFile, dataFile);
}

function sendJson(res, statusCode, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
  });
  res.end(body);
}

async function parseJsonBody(req) {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const raw = Buffer.concat(chunks).toString('utf8').trim();
  if (!raw) return {};
  return JSON.parse(raw);
}

export function createApp({ dataFile = path.join(__dirname, 'data', 'tasks.json') } = {}) {
  return http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);
      const pathname = url.pathname;

      if (req.method === 'GET' && pathname === '/') {
        const html = await readFile(path.join(PUBLIC_DIR, 'index.html'), 'utf8');
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
        res.end(html);
        return;
      }

      if (req.method === 'GET' && pathname === '/api/stats') {
        const store = await readStore(dataFile);
        const done = store.tasks.filter((t) => t.status === 'done').length;
        const open = store.tasks.length - done;
        sendJson(res, 200, { total: store.tasks.length, open, done });
        return;
      }

      if (req.method === 'GET' && pathname === '/api/tasks') {
        const store = await readStore(dataFile);
        const q = (url.searchParams.get('q') || '').trim().toLowerCase();
        const st = url.searchParams.get('status') || '';
        const pr = url.searchParams.get('priority') || '';

        let items = [...store.tasks];
        if (q) {
          items = items.filter(
            (t) => t.title.toLowerCase().includes(q) || t.notes.toLowerCase().includes(q)
          );
        }
        if (st && VALID_STATUSES.has(st)) items = items.filter((t) => t.status === st);
        if (pr && VALID_PRIORITIES.has(pr)) items = items.filter((t) => t.priority === pr);
        items.sort((a, b) => b.id - a.id);
        sendJson(res, 200, items);
        return;
      }

      if (req.method === 'POST' && pathname === '/api/tasks') {
        let body;
        try {
          body = await parseJsonBody(req);
        } catch {
          sendJson(res, 400, { detail: 'Invalid JSON payload' });
          return;
        }
        const title = typeof body.title === 'string' ? body.title.trim() : '';
        const notes = typeof body.notes === 'string' ? body.notes.trim() : '';
        const priority = body.priority ?? 'medium';
        if (!title || title.length > 160) {
          sendJson(res, 422, { detail: 'title must be 1-160 non-blank characters' });
          return;
        }
        if (!VALID_PRIORITIES.has(priority)) {
          sendJson(res, 422, { detail: 'priority must be low, medium, or high' });
          return;
        }

        const store = await readStore(dataFile);
        const task = {
          id: store.nextId++,
          title,
          notes,
          priority,
          status: 'open',
          created_at: new Date().toISOString(),
        };
        store.tasks.push(task);
        await writeStore(dataFile, store);
        sendJson(res, 201, task);
        return;
      }

      const taskMatch = pathname.match(/^\/api\/tasks\/(\d+)$/);
      if (taskMatch) {
        const id = Number(taskMatch[1]);
        const store = await readStore(dataFile);
        const idx = store.tasks.findIndex((t) => t.id === id);

        if (req.method === 'PUT') {
          if (idx === -1) {
            sendJson(res, 404, { detail: 'Task not found' });
            return;
          }
          const body = await parseJsonBody(req);
          const task = store.tasks[idx];
          if (body.title !== undefined) {
            const clean = String(body.title).trim();
            if (!clean) {
              sendJson(res, 422, { detail: 'title must not be empty' });
              return;
            }
            task.title = clean;
          }
          if (body.notes !== undefined) task.notes = String(body.notes).trim();
          if (body.priority !== undefined) {
            if (!VALID_PRIORITIES.has(body.priority)) {
              sendJson(res, 422, { detail: 'invalid priority' });
              return;
            }
            task.priority = body.priority;
          }
          if (body.status !== undefined) {
            if (!VALID_STATUSES.has(body.status)) {
              sendJson(res, 422, { detail: 'invalid status' });
              return;
            }
            task.status = body.status;
          }
          await writeStore(dataFile, store);
          sendJson(res, 200, task);
          return;
        }

        if (req.method === 'DELETE') {
          if (idx === -1) {
            sendJson(res, 404, { detail: 'Task not found' });
            return;
          }
          store.tasks.splice(idx, 1);
          await writeStore(dataFile, store);
          res.writeHead(204);
          res.end();
          return;
        }
      }

      sendJson(res, 404, { detail: 'Not found' });
    } catch (err) {
      sendJson(res, 500, { detail: err.message || 'Internal server error' });
    }
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT || 8002);
  const dataFile = process.env.DEVPULSE_V2_DATA || path.join(__dirname, 'data', 'tasks.json');
  const server = createApp({ dataFile });
  server.listen(port, '127.0.0.1', () => {
    console.log(`DevPulse v2 listening on http://127.0.0.1:${port}`);
  });
}
