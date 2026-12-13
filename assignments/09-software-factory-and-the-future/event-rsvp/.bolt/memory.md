# Project memory

## Product intent & audience

- Event RSVP app: organizers manage events (CRUD); visitors RSVP yes/no with name + email.
- Key entities: Event (title, description, date/time, location, capacity int), RSVP (name, email, status, linked to event).
- Capacity enforcement: block new "yes" RSVPs when full, show "Event full"; "no" RSVPs always allowed.
- Live display of yes-RSVP count vs. capacity on every event.
- Friendly validation: required fields, valid email format.

## Brand personality & voice

- Friendly, approachable, clear; helpful plain-language error messages rather than technical ones.

## Visual design & UX direction

- Three-screen flow: events list (cards with date, location, live "X going / spots left" bar), event detail (info + RSVP form + "Who's coming" list), create/edit event form.
- Capacity bar turns amber with an "Event full" badge when capacity reached.
- Clean, simple, non-generic aesthetic per `.bolt/prompt` styling instructions; Tailwind classes, lucide-react icons.
- Shared event form component used for both create and edit.

## Decisions, constraints & rationale

- Stack: Vite + React (JSX, hooks, Tailwind, lucide-react only) with Supabase as persistent storage.
- Supabase tables created with row-level security enabled.
- RSVP "upsert" behavior: re-submitting with the same email updates that person's existing RSVP instead of creating a duplicate.
- Capacity validation range: 1–100,000; also validates date fields.
- Imports use `@/` alias (see `.bolt/prompt`); project passes type check and production build.
- Local run: `npm install` then `npm run dev`.

## Open questions & assumptions

- No auth/login for organizers — CRUD is open; may need protection later.
- Email uniqueness per event assumed (upsert on same email); no email verification.
- No notification/confirmation emails sent on RSVP.
- Capacity overbooking edge case (capacity edited below current yes-count) handling not yet specified.