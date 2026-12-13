import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { after, before, test } from 'node:test';
import { createApp } from '../src/app.js';
import { openStore } from '../src/db.js';

let store;
let server;
let base;

before(async () => {
  store = openStore(':memory:');
  server = createApp(store).listen(0, '127.0.0.1');
  await new Promise((resolve) => server.once('listening', resolve));
  base = `http://127.0.0.1:${server.address().port}`;
});

after(() => {
  server.close();
  server.closeAllConnections();
  store.close();
});

const EVENT = {
  title: 'Picnic',
  description: 'Bring a blanket.',
  startsAt: '2099-06-01T18:30',
  location: 'Dolores Park',
  capacity: '2',
};

const get = (url) => fetch(base + url);
const post = (url, fields = {}) =>
  fetch(base + url, { method: 'POST', body: new URLSearchParams(fields), redirect: 'manual' });

async function createEvent(overrides) {
  const res = await post('/events', { ...EVENT, ...overrides });
  assert.equal(res.status, 303);
  return Number(res.headers.get('location').match(/\/events\/(\d+)/)[1]);
}

const rsvp = (id, email, status = 'yes', name = 'Sam') =>
  post(`/events/${id}/rsvps`, { name, email, status });

test('creates, shows, edits and deletes an event', async () => {
  const id = await createEvent();
  const page = await (await get(`/events/${id}`)).text();
  assert.match(page, /Picnic/);
  assert.match(page, /June 1, 2099/);
  assert.match(page, /6:30/);
  assert.match(await (await get('/')).text(), /Picnic/);
  assert.match(await (await get(`/events/${id}/edit`)).text(), /value="2099-06-01T18:30"/);

  assert.equal((await post(`/events/${id}`, { ...EVENT, title: 'Beach day' })).status, 303);
  assert.equal(store.getEvent(id).title, 'Beach day');

  await rsvp(id, 'sam@example.com');
  assert.equal((await post(`/events/${id}/delete`)).status, 303);
  assert.equal((await get(`/events/${id}`)).status, 404);
  assert.equal(store.listRsvps(id).length, 0, 'RSVPs go with the event');
});

test('rejects invalid events and keeps what was typed', async () => {
  const before = store.listEvents().length;
  const res = await post('/events', { title: 'Only a title' });
  assert.equal(res.status, 422);
  const page = await res.text();
  assert.match(page, /value="Only a title"/);
  for (const message of ['Enter a description', 'Enter a location', 'Choose a date', 'Enter a capacity']) {
    assert.match(page, new RegExp(message));
  }
  for (const bad of [
    { title: '   ' },
    { capacity: '0' },
    { capacity: '-1' },
    { capacity: '2.5' },
    { capacity: 'ten' },
    { startsAt: '2099-02-30T10:00' },
    { startsAt: 'soon' },
    { title: 'x'.repeat(121) },
  ]) {
    assert.equal((await post('/events', { ...EVENT, ...bad })).status, 422, JSON.stringify(bad));
  }
  assert.equal(store.listEvents().length, before);
});

test('rejects invalid RSVPs', async () => {
  const id = await createEvent();
  for (const email of ['', 'sam', 'sam@', 'sam@example', 'a b@example.com', 'sam@example..com']) {
    assert.equal((await rsvp(id, email)).status, 422, email);
  }
  assert.equal((await rsvp(id, 'sam@example.com', 'maybe')).status, 422);
  assert.equal((await rsvp(id, 'sam@example.com', 'yes', ' ')).status, 422);
  assert.equal(store.listRsvps(id).length, 0);
});

test('blocks yes once full, still accepts no, and reopens when a spot frees up', async () => {
  const id = await createEvent();
  await rsvp(id, 'a@example.com');
  await rsvp(id, 'b@example.com');

  const blocked = await rsvp(id, 'c@example.com');
  assert.equal(blocked.status, 409);
  assert.match(await blocked.text(), /Event full/);
  assert.equal((await rsvp(id, 'c@example.com', 'no')).status, 303);
  assert.equal((await rsvp(id, 'c@example.com')).status, 409, 'no to yes needs a spot');
  assert.equal((await rsvp(id, 'a@example.com')).status, 303, 'existing yes keeps their spot');
  assert.equal(store.getEvent(id).yes_count, 2);

  assert.equal((await rsvp(id, 'a@example.com', 'no')).status, 303);
  assert.equal((await rsvp(id, 'c@example.com')).status, 303);
  assert.equal(store.getEvent(id).yes_count, 2);
});

test('simultaneous RSVPs never exceed capacity', async () => {
  const id = await createEvent({ capacity: '5' });
  const results = await Promise.all(
    Array.from({ length: 30 }, (_, i) => rsvp(id, `guest${i}@example.com`)),
  );
  assert.equal(results.filter((res) => res.status === 303).length, 5);
  assert.equal(store.getEvent(id).yes_count, 5);
});

test('one email counts once, ignoring case', async () => {
  const id = await createEvent();
  await rsvp(id, 'sam@example.com');
  await rsvp(id, 'SAM@example.com');
  assert.equal(store.getEvent(id).yes_count, 1);
});

test('capacity cannot drop below the number going', async () => {
  const id = await createEvent();
  await rsvp(id, 'a@example.com');
  await rsvp(id, 'b@example.com');
  const res = await post(`/events/${id}`, { ...EVENT, capacity: '1' });
  assert.equal(res.status, 422);
  assert.match(await res.text(), /below 2/);
  assert.equal(store.getEvent(id).capacity, 2);
});

test('the counts endpoint reports yes RSVPs only', async () => {
  const id = await createEvent();
  await rsvp(id, 'a@example.com');
  await rsvp(id, 'b@example.com', 'no');
  const counts = await (await get('/api/counts')).json();
  assert.deepEqual(counts.find((count) => count.id === id), { id, yes: 1, capacity: 2 });
});

test('escapes user text and keeps emails off the page', async () => {
  const id = await createEvent({ title: '<script>alert(1)</script>' });
  await rsvp(id, 'private@example.com', 'yes', '<img src=x>');
  const page = await (await get(`/events/${id}`)).text();
  assert.doesNotMatch(page, /<script>alert|<img src=x>/);
  assert.doesNotMatch(page, /private@example\.com/);
});

test('unknown pages and events show a friendly 404', async () => {
  for (const url of ['/nope', '/events/999999', '/events/abc', '/events/1e3']) {
    const res = await get(url);
    assert.equal(res.status, 404, url);
    assert.match(await res.text(), /Page not found/);
  }
});

test('data survives closing and reopening the database', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'event-rsvp-'));
  const file = path.join(dir, 'nested', 'rsvp.db');
  try {
    const first = openStore(file);
    const id = first.createEvent({ ...EVENT, capacity: 2 });
    first.saveRsvp(id, { name: 'Sam', email: 'sam@example.com', status: 'yes' });
    first.close();

    const second = openStore(file);
    assert.equal(second.getEvent(id).yes_count, 1);
    second.close();
  } finally {
    fs.rmSync(dir, { recursive: true });
  }
});

test('an event that has started does not accept RSVPs', async () => {
  const id = await createEvent({ startsAt: '2020-01-01T10:00' });
  const res = await rsvp(id, 'late@example.com');
  assert.equal(res.status, 409);
  const page = await res.text();
  assert.match(page, /RSVPs are closed/);
  assert.doesNotMatch(page, /data-rsvp-form/);
  assert.equal(store.listRsvps(id).length, 0);
});

test('refuses forms submitted from another site', async () => {
  const id = await createEvent();
  const send = (site) =>
    fetch(`${base}/events/${id}/delete`, {
      method: 'POST',
      headers: { 'Sec-Fetch-Site': site },
      redirect: 'manual',
    });
  for (const site of ['cross-site', 'same-site']) assert.equal((await send(site)).status, 403);
  assert.ok(store.getEvent(id));
  assert.equal((await send('same-origin')).status, 303);
  assert.equal(store.getEvent(id), undefined);
});
