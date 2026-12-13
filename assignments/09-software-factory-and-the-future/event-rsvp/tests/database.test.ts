import { readFileSync, readdirSync } from 'node:fs';
import { PGlite } from '@electric-sql/pglite';
import { beforeEach, expect, test } from 'vitest';

// Runs the real migrations in an in-memory Postgres, then acts as a public visitor.
const migrations = readdirSync('supabase/migrations').sort();
let db: PGlite;
let eventId: string;

const rsvp = (email: string, status = 'yes', name = 'Ana') =>
  db.query('SELECT submit_rsvp($1, $2, $3, $4)', [eventId, name, email, status]);
const going = async () =>
  (await db.query<{ n: number }>("SELECT count(*)::int AS n FROM rsvps WHERE status = 'yes'")).rows[0].n;

beforeEach(async () => {
  db = new PGlite();
  await db.exec('CREATE ROLE anon; CREATE ROLE authenticated;');
  for (const file of migrations) await db.exec(readFileSync(`supabase/migrations/${file}`, 'utf8'));
  await db.exec('SET ROLE anon');
  const { rows } = await db.query<{ id: string }>(
    "INSERT INTO events (title, starts_at, location, capacity) VALUES ('Party', '2030-01-01', 'Here', 2) RETURNING id"
  );
  eventId = rows[0].id;
});

test('blocks a yes once the event is full, but still accepts a no', async () => {
  await rsvp('a@example.com');
  await rsvp('b@example.com');
  await expect(rsvp('c@example.com')).rejects.toThrow('event_full');
  await rsvp('c@example.com', 'no');
  expect(await going()).toBe(2);
});

test('someone already going can resubmit when full, in any letter case', async () => {
  await rsvp('a@example.com');
  await rsvp('b@example.com');
  await rsvp('A@Example.com');
  expect(await going()).toBe(2);
});

test('changing to no frees a spot', async () => {
  await rsvp('a@example.com');
  await rsvp('b@example.com');
  await rsvp('a@example.com', 'no');
  await rsvp('c@example.com');
  expect(await going()).toBe(2);
});

test.each([
  ['blank name', 'a@example.com', 'yes', '  '],
  ['bad email', 'nope', 'yes', 'Ana'],
  ['bad status', 'a@example.com', 'maybe', 'Ana'],
])('rejects a %s', async (_label, email, status, name) => {
  await expect(rsvp(email, status, name)).rejects.toThrow('invalid_rsvp');
});

test('visitors can read names but not emails', async () => {
  await rsvp('a@example.com');
  const { rows } = await db.query('SELECT attendee_name, status FROM rsvps');
  expect(rows).toEqual([{ attendee_name: 'Ana', status: 'yes' }]);
  await expect(db.query('SELECT attendee_email FROM rsvps')).rejects.toThrow('permission denied');
});

test('visitors cannot write to rsvps directly', async () => {
  await rsvp('a@example.com');
  await expect(
    db.query("INSERT INTO rsvps (event_id, attendee_name, attendee_email, status) VALUES ($1, 'X', 'x@example.com', 'yes')", [eventId])
  ).rejects.toThrow('permission denied');
  await expect(db.query("UPDATE rsvps SET status = 'no'")).rejects.toThrow('permission denied');
  await expect(db.query('DELETE FROM rsvps')).rejects.toThrow('permission denied');
});

test('capacity cannot drop below the number going', async () => {
  await rsvp('a@example.com');
  await rsvp('b@example.com');
  await expect(db.query('UPDATE events SET capacity = 1')).rejects.toThrow('capacity_below_attendance');
  await db.query('UPDATE events SET capacity = 3');
});

test('deleting an event removes its RSVPs', async () => {
  await rsvp('a@example.com');
  await db.query('DELETE FROM events');
  expect(await going()).toBe(0);
});
