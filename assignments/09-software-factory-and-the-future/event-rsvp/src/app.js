import path from 'node:path';
import express from 'express';
import { LIMITS, parseEvent, parseRsvp } from './validation.js';

const ROOT = path.join(import.meta.dirname, '..');

// Shown after a redirect via ?notice=key, so the URL never carries raw text.
const NOTICES = {
  created: 'Event created.',
  updated: 'Changes saved.',
  deleted: 'Event deleted.',
  'rsvp-yes': 'You’re going. Your spot is saved.',
  'rsvp-no': 'Thanks for letting us know you can’t make it.',
};

// Event times are wall-clock times at the venue. Parsing and formatting both in
// UTC shows exactly what was entered, whatever the server's timezone.
function formatDate(startsAt) {
  const date = new Date(`${startsAt}Z`);
  const format = (options) =>
    new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', ...options }).format(date);
  return {
    month: format({ month: 'short' }),
    day: format({ day: 'numeric' }),
    time: format({ hour: 'numeric', minute: '2-digit' }),
    weekday: format({ weekday: 'long' }),
    full: format({ dateStyle: 'full', timeStyle: 'short' }),
  };
}

function localNow() {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

const isPast = (event) => event.starts_at < localNow();

const hasErrors = (errors) => Object.keys(errors).length > 0;

export function createApp(store) {
  const app = express();
  app.disable('x-powered-by');
  app.set('view engine', 'ejs');
  app.set('views', path.join(ROOT, 'views'));
  Object.assign(app.locals, { LIMITS, formatDate });

  app.use((req, res, next) => {
    res.set({
      'Content-Security-Policy': "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
      'X-Content-Type-Options': 'nosniff',
    });
    res.locals.notice = Object.hasOwn(NOTICES, String(req.query.notice))
      ? NOTICES[req.query.notice]
      : null;
    next();
  });
  app.use(express.static(path.join(ROOT, 'public')));
  // Browsers say where a form was submitted from. Refuse forms on other sites, which could
  // otherwise edit or delete events through a visitor's browser.
  app.use((req, res, next) => {
    const site = req.get('Sec-Fetch-Site');
    if (req.method === 'POST' && site && site !== 'same-origin' && site !== 'none') {
      return res.status(403).render('error', {
        title: 'Request blocked',
        message: 'That form was sent from another website. Open the event here and try again.',
      });
    }
    next();
  });
  app.use(express.urlencoded({ extended: false }));

  const notFound = (res) =>
    res.status(404).render('error', {
      title: 'Page not found',
      message: 'This event may have been deleted, or the link may be wrong.',
    });

  const renderEvent = (res, event, { values = {}, errors = {} } = {}) =>
    res.render('event', {
      event,
      past: isPast(event),
      rsvps: store.listRsvps(event.id),
      values,
      errors,
    });

  // Loads req.event for every /events/:id route.
  app.param('id', (req, res, next, id) => {
    req.event = /^\d{1,15}$/.test(id) ? store.getEvent(Number(id)) : undefined;
    if (!req.event) return notFound(res);
    next();
  });

  app.get('/', (req, res) => {
    const events = store.listEvents();
    res.render('index', {
      upcoming: events.filter((event) => !isPast(event)),
      past: events.filter(isPast).reverse(),
    });
  });

  // Polled by public/app.js to keep the counts on open pages current.
  app.get('/api/counts', (req, res) => {
    res.set('Cache-Control', 'no-store').json(
      store.listEvents().map((event) => ({
        id: event.id,
        yes: event.yes_count,
        capacity: event.capacity,
      })),
    );
  });

  app.get('/events', (req, res) => res.redirect('/'));

  app.get('/events/new', (req, res) => {
    res.render('event-form', { event: null, values: {}, errors: {} });
  });

  app.post('/events', (req, res) => {
    const { values, errors } = parseEvent(req.body);
    if (hasErrors(errors)) {
      return res.status(422).render('event-form', { event: null, values, errors });
    }
    res.redirect(303, `/events/${store.createEvent(values)}?notice=created`);
  });

  app.get('/events/:id', (req, res) => renderEvent(res, req.event));

  app.get('/events/:id/edit', (req, res) => {
    const { event } = req;
    res.render('event-form', { event, values: { ...event, startsAt: event.starts_at }, errors: {} });
  });

  app.post('/events/:id', (req, res) => {
    const { event } = req;
    const { values, errors } = parseEvent(req.body);
    if (!hasErrors(errors)) {
      const result = store.updateEvent(event.id, values);
      if (result === 'ok') return res.redirect(303, `/events/${event.id}?notice=updated`);
      if (result === 'not_found') return notFound(res);
      const going = store.getEvent(event.id)?.yes_count;
      errors.capacity = `Capacity can’t go below ${going}, the number of people already going.`;
    }
    res.status(422).render('event-form', { event, values, errors });
  });

  app.post('/events/:id/delete', (req, res) => {
    store.deleteEvent(req.event.id);
    res.redirect(303, '/?notice=deleted');
  });

  // Reached by reloading the address bar after a rejected RSVP.
  app.get('/events/:id/rsvps', (req, res) => res.redirect(`/events/${req.event.id}`));

  app.post('/events/:id/rsvps', (req, res) => {
    const { id } = req.event;
    // The page hides the form for a past event; its message explains why.
    if (isPast(req.event)) return renderEvent(res.status(409), req.event);
    const { values, errors } = parseRsvp(req.body);
    if (hasErrors(errors)) {
      return renderEvent(res.status(422), req.event, { values, errors });
    }

    const result = store.saveRsvp(id, values);
    if (result === 'not_found') return notFound(res);
    if (result === 'full') {
      errors.status = 'Event full. Your RSVP wasn’t saved because every spot is taken.';
      return renderEvent(res.status(409), store.getEvent(id), { values, errors });
    }
    res.redirect(303, `/events/${id}?notice=rsvp-${values.status}`);
  });

  app.use((req, res) => notFound(res));

  app.use((err, req, res, next) => {
    if (res.headersSent) return next(err);
    const status = err.status >= 400 && err.status < 500 ? err.status : 500;
    if (status === 500) console.error(err);
    res.status(status).render('error', {
      title: status === 500 ? 'Something went wrong' : 'We couldn’t read that request',
      message:
        status === 413
          ? 'That’s more text than we can accept. Go back, shorten it, and try again.'
          : 'Go back and try again.',
    });
  });

  return app;
}
