import fs from 'node:fs';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';

const SCHEMA = `
  CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    description TEXT    NOT NULL,
    starts_at   TEXT    NOT NULL, -- local wall-clock time, YYYY-MM-DDTHH:MM
    location    TEXT    NOT NULL,
    capacity    INTEGER NOT NULL CHECK (capacity > 0)
  );

  CREATE TABLE IF NOT EXISTS rsvps (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    name     TEXT    NOT NULL,
    email    TEXT    NOT NULL COLLATE NOCASE,
    status   TEXT    NOT NULL CHECK (status IN ('yes', 'no')),
    UNIQUE (event_id, email)
  );
`;

const SELECT_EVENT = `
  SELECT e.*,
         (SELECT COUNT(*) FROM rsvps r WHERE r.event_id = e.id AND r.status = 'yes') AS yes_count
  FROM events e
`;

/** Opens the SQLite store. Pass ':memory:' for a throwaway database. */
export function openStore(filename) {
  if (filename !== ':memory:') {
    fs.mkdirSync(path.dirname(path.resolve(filename)), { recursive: true });
  }
  const db = new DatabaseSync(filename);
  db.exec('PRAGMA foreign_keys = ON; PRAGMA busy_timeout = 5000;');
  db.exec(SCHEMA);

  // IMMEDIATE takes the write lock before reading, so the seat count a
  // transaction checks cannot change before it writes.
  function transaction(fn) {
    db.exec('BEGIN IMMEDIATE');
    try {
      const result = fn();
      db.exec('COMMIT');
      return result;
    } catch (err) {
      db.exec('ROLLBACK');
      throw err;
    }
  }

  const getEvent = (id) => db.prepare(`${SELECT_EVENT} WHERE e.id = ?`).get(id);

  return {
    getEvent,

    listEvents: () => db.prepare(`${SELECT_EVENT} ORDER BY e.starts_at, e.id`).all(),

    createEvent({ title, description, startsAt, location, capacity }) {
      const { lastInsertRowid } = db
        .prepare(
          `INSERT INTO events (title, description, starts_at, location, capacity)
           VALUES (?, ?, ?, ?, ?)`,
        )
        .run(title, description, startsAt, location, capacity);
      return Number(lastInsertRowid);
    },

    /** Returns 'ok', 'not_found', or 'below_yes_count' if it would strand attendees. */
    updateEvent(id, { title, description, startsAt, location, capacity }) {
      return transaction(() => {
        const event = getEvent(id);
        if (!event) return 'not_found';
        if (capacity < event.yes_count) return 'below_yes_count';
        db.prepare(
          `UPDATE events
           SET title = ?, description = ?, starts_at = ?, location = ?, capacity = ?
           WHERE id = ?`,
        ).run(title, description, startsAt, location, capacity, id);
        return 'ok';
      });
    },

    deleteEvent: (id) => db.prepare('DELETE FROM events WHERE id = ?').run(id).changes > 0,

    listRsvps: (eventId) =>
      db.prepare('SELECT * FROM rsvps WHERE event_id = ? ORDER BY id').all(eventId),

    /**
     * Records a reply. One reply per email per event: replying again replaces
     * the earlier answer. Returns 'ok', 'not_found', or 'full'.
     */
    saveRsvp(eventId, { name, email, status }) {
      return transaction(() => {
        const event = getEvent(eventId);
        if (!event) return 'not_found';

        const existing = db
          .prepare('SELECT status FROM rsvps WHERE event_id = ? AND email = ?')
          .get(eventId, email);
        const needsSeat = status === 'yes' && existing?.status !== 'yes';
        if (needsSeat && event.yes_count >= event.capacity) return 'full';

        db.prepare(
          `INSERT INTO rsvps (event_id, name, email, status) VALUES (?, ?, ?, ?)
           ON CONFLICT (event_id, email)
           DO UPDATE SET name = excluded.name, status = excluded.status`,
        ).run(eventId, name, email, status);
        return 'ok';
      });
    },

    close: () => db.close(),
  };
}
