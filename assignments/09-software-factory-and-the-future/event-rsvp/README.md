# Event RSVP

Create events and collect yes/no RSVPs, with capacity enforced and live counts.

Built with Express, EJS templates, and SQLite through Node's built-in `node:sqlite`
module. There is no build step and no database server.

## Prerequisites

- Node.js 22.13 or newer (check with `node -v`)

## Install and run

```sh
npm install
npm start
```

Open <http://127.0.0.1:3000>. Stop the server with Ctrl+C.

Some Node versions print an `ExperimentalWarning` about SQLite on startup. It is harmless.

| Command | What it does |
| --- | --- |
| `npm start` | Runs the app |
| `npm run dev` | Runs the app and restarts when server code changes |
| `npm test` | Runs the tests against an in-memory database |

## Environment variables

All optional.

| Variable | Default | Purpose |
| --- | --- | --- |
| `PORT` | `3000` | Port to listen on |
| `HOST` | `127.0.0.1` | Address to bind. The default only accepts connections from this computer |
| `DB_PATH` | `data/rsvp.db` | SQLite file, created on first run |

For example: `PORT=4000 npm start`

To start over with no data, stop the server and delete the `data/` folder.

## How it behaves

- **Capacity:** the seat check and the write happen in one database transaction, so
  simultaneous RSVPs can't overfill an event. When it is full, visitors can still reply no.
- **One reply per email:** replying again with the same email replaces the earlier answer.
  Changing a yes to a no frees the spot.
- **Editing capacity:** it can't be set below the number of people already going.
- **Live counts:** open pages refresh their counts every 3 seconds.
- **Times:** shown exactly as entered, with no timezone conversion. The server's clock
  decides whether an event is listed as upcoming or past. RSVPs close when an event starts.
- **Cross-site forms:** changes submitted from another website are refused with a 403.

## Limitations

There are no accounts. Anyone who can open the app can edit or delete any event, and can
change someone's RSVP if they know that person's email. Add authentication before putting
this on a public network.

Attendee names are shown on the event page. Emails are stored but never displayed.

## Layout

```
server.js           Reads the environment and starts the server
src/app.js          Routes
src/db.js           Schema, queries, and capacity rules
src/validation.js   Form validation
views/              EJS templates
public/             Stylesheet, icon, and browser script
test/               Tests
```
