import path from 'node:path';
import { createApp } from './src/app.js';
import { openStore } from './src/db.js';

const port = Number(process.env.PORT || 3000);
const host = process.env.HOST || '127.0.0.1';
const dbPath = process.env.DB_PATH || path.join(import.meta.dirname, 'data', 'rsvp.db');

const store = openStore(dbPath);
const server = createApp(store).listen(port, host, (err) => {
  if (err) {
    console.error(
      err.code === 'EADDRINUSE'
        ? `Port ${port} is already in use. Try: PORT=${port + 1} npm start`
        : err.message,
    );
    process.exit(1);
  }
  console.log(`Event RSVP is running at http://${host}:${port}`);
});

for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => {
    server.close(() => {
      store.close();
      process.exit(0);
    });
    server.closeAllConnections();
  });
}
