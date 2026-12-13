# Event RSVP

Create events and collect yes/no RSVPs, with a capacity limit per event. Generated with
[bolt.new](https://bolt.new/), then reviewed and fixed. See [writeup.md](writeup.md).

Built with React, Vite, Tailwind and a [Supabase](https://supabase.com/) Postgres database.

## Prerequisites
- Node.js 24, or 22.13 and later 22.x
- A Supabase project (the free plan is enough)

## Install
```bash
npm install
cp .env.example .env
```

Fill in `.env`. Both values are in your Supabase project's API settings.

| Variable | Value |
|---|---|
| `VITE_SUPABASE_URL` | The project URL |
| `VITE_SUPABASE_ANON_KEY` | The public `anon` key. Never use the `service_role` key, because this value is sent to every visitor. |

Then create the tables: in the Supabase SQL editor, run both files in `supabase/migrations/`,
oldest first. RSVPs do not work without the second one.

## Run
```bash
npm run dev      # http://localhost:5173
npm test         # no Supabase project needed
npm run build    # production build in dist/
```

`npm run lint` and `npm run typecheck` are also available.

## How RSVPs work
- The app saves RSVPs through the database function `submit_rsvp`, which checks capacity.
- Using the same email again changes the earlier answer.
- When an event is full, "no" is still accepted.

## Known limits
- There is no sign-in, so anyone can create, edit or delete events.
- Emails are not verified. Someone who knows an attendee's email can change that person's answer.
- The count updates when a page loads and after you RSVP, not while you watch.
- Past events stay listed and still accept RSVPs.
