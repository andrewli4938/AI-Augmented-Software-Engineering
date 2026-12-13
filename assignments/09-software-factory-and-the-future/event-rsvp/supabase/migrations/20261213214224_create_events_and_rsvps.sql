/*
# Create events and rsvps tables (single-tenant, no auth)

1. New Tables
- `events`
  - `id` (uuid, primary key, default gen_random_uuid())
  - `title` (text, not null)
  - `description` (text)
  - `starts_at` (timestamptz, not null) — event date and time
  - `location` (text, not null)
  - `capacity` (integer, not null, must be >= 0)
  - `created_at` (timestamptz, default now())
  - `updated_at` (timestamptz, default now())
- `rsvps`
  - `id` (uuid, primary key, default gen_random_uuid())
  - `event_id` (uuid, not null, foreign key to events, deleted with its event)
  - `attendee_name` (text, not null)
  - `attendee_email` (text, not null)
  - `status` (text, not null, one of 'yes' / 'no', constrained by check)
  - `created_at` (timestamptz, default now())
  - One RSVP per (event_id, attendee_email): updating an existing email
    re-submits that attendee's answer instead of creating duplicates.
2. Security
- Enable RLS on both tables.
- Grant SELECT/INSERT/UPDATE/DELETE to `anon` and `authenticated` — this app
  has no sign-in screen and the data is intentionally public/shared.
- Policies allow full CRUD for those roles (USING/WITH CHECK true).
3. Notes
- Capacity enforcement (blocking "yes" once full) is handled in the
  application layer by counting confirmed RSVPs before submitting.
*/

CREATE TABLE IF NOT EXISTS events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  description text,
  starts_at timestamptz NOT NULL,
  location text NOT NULL,
  capacity integer NOT NULL CHECK (capacity >= 0),
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS rsvps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id uuid NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  attendee_name text NOT NULL,
  attendee_email text NOT NULL,
  status text NOT NULL CHECK (status IN ('yes', 'no')),
  created_at timestamptz DEFAULT now(),
  UNIQUE (event_id, attendee_email)
);

CREATE INDEX IF NOT EXISTS rsvps_event_id_idx ON rsvps (event_id);

ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE rsvps ENABLE ROW LEVEL SECURITY;

GRANT SELECT, INSERT, UPDATE, DELETE ON events TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON rsvps TO anon, authenticated;

DROP POLICY IF EXISTS "Public read events" ON events;
CREATE POLICY "Public read events" ON events FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public insert events" ON events;
CREATE POLICY "Public insert events" ON events FOR INSERT TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "Public update events" ON events;
CREATE POLICY "Public update events" ON events FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Public delete events" ON events;
CREATE POLICY "Public delete events" ON events FOR DELETE TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public read rsvps" ON rsvps;
CREATE POLICY "Public read rsvps" ON rsvps FOR SELECT TO anon, authenticated USING (true);

DROP POLICY IF EXISTS "Public insert rsvps" ON rsvps;
CREATE POLICY "Public insert rsvps" ON rsvps FOR INSERT TO anon, authenticated WITH CHECK (true);

DROP POLICY IF EXISTS "Public update rsvps" ON rsvps;
CREATE POLICY "Public update rsvps" ON rsvps FOR UPDATE TO anon, authenticated USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "Public delete rsvps" ON rsvps;
CREATE POLICY "Public delete rsvps" ON rsvps FOR DELETE TO anon, authenticated USING (true);