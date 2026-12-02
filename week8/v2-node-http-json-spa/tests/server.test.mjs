import test from 'node:test';
import assert from 'node:assert/strict';
import os from 'node:os';
import path from 'node:path';
import { mkdtemp, rm } from 'node:fs/promises';
import { createApp } from '../server.js';

test('DevPulse v2 Node.js full CRUD, validation, and filtering', async () => {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'devpulse-v2-'));
  const server = createApp({ dataFile: path.join(dir, 'tasks.json') });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address();
  const base = `http://127.0.0.1:${port}`;

  try {
    const home = await fetch(`${base}/`);
    assert.equal(home.status, 200);

    // Create task
    const createRes = await fetch(`${base}/api/tasks`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: 'Ship Node API', notes: 'Atomic JSON write', priority: 'high' }),
    });
    assert.equal(createRes.status, 201);
    const created = await createRes.json();
    assert.equal(created.title, 'Ship Node API');

    // Validation error on blank title
    const badRes = await fetch(`${base}/api/tasks`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: '   ' }),
    });
    assert.equal(badRes.status, 422);

    // Search filter
    const search = await (await fetch(`${base}/api/tasks?q=Atomic`)).json();
    assert.equal(search.length, 1);

    // Update status -> done
    const upd = await fetch(`${base}/api/tasks/${created.id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: 'done' }),
    });
    assert.equal(upd.status, 200);
    assert.equal((await upd.json()).status, 'done');

    const stats = await (await fetch(`${base}/api/stats`)).json();
    assert.deepEqual(stats, { total: 1, open: 0, done: 1 });

    // Delete & 404
    assert.equal((await fetch(`${base}/api/tasks/${created.id}`, { method: 'DELETE' })).status, 204);
    assert.equal((await fetch(`${base}/api/tasks/${created.id}`, { method: 'DELETE' })).status, 404);
  } finally {
    await new Promise((resolve) => server.close(resolve));
    await rm(dir, { recursive: true, force: true });
  }
});
