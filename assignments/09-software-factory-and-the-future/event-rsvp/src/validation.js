export const LIMITS = {
  title: 120,
  description: 2000,
  location: 200,
  capacity: 100000,
  name: 100,
  email: 254,
};

// Deliberately simple: something@domain.tld, with no spaces or stray dots.
const EMAIL = /^[^\s@<>(),;:"]+@[a-z0-9-]+(\.[a-z0-9-]+)+$/i;

const text = (value) => (typeof value === 'string' ? value.replace(/\r\n/g, '\n').trim() : '');

function isRealDateTime(value) {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(value)) return false;
  // Round-tripping rejects dates like 30 February, which Date rolls over.
  const date = new Date(`${value}Z`);
  return !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 16) === value;
}

function checkText(errors, values, field, emptyMessage) {
  if (!values[field]) errors[field] = emptyMessage;
  else if (values[field].length > LIMITS[field]) {
    errors[field] = `Keep this to ${LIMITS[field]} characters or fewer.`;
  }
}

/** Returns { values, errors }. The input is valid when errors is empty. */
export function parseEvent(body = {}) {
  const values = {
    title: text(body.title),
    description: text(body.description),
    startsAt: text(body.startsAt),
    location: text(body.location),
    capacity: text(body.capacity),
  };
  const errors = {};

  checkText(errors, values, 'title', 'Enter a title.');
  checkText(errors, values, 'description', 'Enter a description.');
  checkText(errors, values, 'location', 'Enter a location.');

  if (!values.startsAt) errors.startsAt = 'Choose a date and time.';
  else if (!isRealDateTime(values.startsAt)) errors.startsAt = 'Enter a valid date and time.';

  const capacity = /^\d+$/.test(values.capacity) ? Number(values.capacity) : NaN;
  if (!values.capacity) errors.capacity = 'Enter a capacity.';
  else if (!(capacity >= 1 && capacity <= LIMITS.capacity)) {
    errors.capacity = `Enter a whole number from 1 to ${LIMITS.capacity.toLocaleString('en-US')}.`;
  } else values.capacity = capacity;

  return { values, errors };
}

/** Returns { values, errors }. The input is valid when errors is empty. */
export function parseRsvp(body = {}) {
  const values = {
    name: text(body.name),
    email: text(body.email),
    status: text(body.status),
  };
  const errors = {};

  checkText(errors, values, 'name', 'Enter your name.');
  checkText(errors, values, 'email', 'Enter your email address.');
  if (!errors.email && !EMAIL.test(values.email)) {
    errors.email = 'Enter a valid email address, like sam@example.com.';
  }
  if (!['yes', 'no'].includes(values.status)) errors.status = 'Choose yes or no.';

  return { values, errors };
}
