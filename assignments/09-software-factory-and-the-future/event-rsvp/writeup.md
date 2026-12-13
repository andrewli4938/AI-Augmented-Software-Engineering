# Week 9 writeup: Event RSVP

> **The assignment asks for bolt.new, and this app was not made with it.** Bolt needs a personal
> account and credits, so a single Claude Code session acted as the generator, using the same
> prompt. The evaluation and fixes below are for that version.

## Prompt and iterations

**Prompt:** the text of [`starter/PROMPT.md`](../starter/PROMPT.md) below its first divider, unchanged,
plus "Create it in the current directory."

**Iterations:** one. The first result met the minimum scope:

| Requirement | Result |
|---|---|
| Create, view, edit, delete events | Yes |
| RSVP yes or no with name and email | Yes |
| Capacity enforced, "Event full" shown | Yes, including 30 RSVPs at once for 5 spots |
| Live count | Yes, pages refresh it every 3 seconds |
| Validation and friendly errors | Yes |
| Persistent storage | Yes, SQLite |

The generator could not start the server in its sandbox, and it said so. It had only run its 11 tests.
The app was then run with `npm start`, tested with `curl` requests, and its event page checked in Chrome.

The first commit on this branch is the app exactly as generated, so the next one shows only the fixes.

## Issues found and fixed

Both were fixed by editing the code directly, with a new test for each, not by prompting again. All 13
tests pass.

### 1. Past events still accepted RSVPs (missing validation)

An RSVP to an event from January 2020 was saved, and the page said "You're going. Your spot is saved."
The generator had listed this in its README as normal behavior, so its own tests could not catch it.

**Fix:** the server refuses the RSVP with a 409, and the page shows "This event has already started, so
RSVPs are closed" instead of the form. The home page now uses the same `isPast` check to sort events,
so the two cannot disagree.

### 2. Any website could delete an event (security)

The app has no logins and trusted every form it received. Another site could include a hidden form
that deletes an event, and a visitor's browser would submit it, even with the app only listening on
the visitor's own computer. A request marked `Sec-Fetch-Site: cross-site` deleted an event.

**Fix:** a POST that the browser marks as coming from another site gets a 403. Browsers set this header
themselves, and a page cannot fake it. Requests without the header, such as from `curl`, still work, so
this protects visitors and is not a login.

### Known and not fixed

- Anyone who can open the app can edit or delete any event.
- Anyone who knows a guest's email address can change that guest's RSVP.

Both need accounts or emailed links, which are outside this scope. The README warns about them.

## What I learned

Generating the app took minutes, and it was better than a quick version built by hand: it handled two
people taking the last spot, kept emails off the page, and had tests. Building by hand forces you to
make each decision, while generating makes them for you, so the work moves to finding the decisions you
disagree with. Both issues here were like that, and neither made a test fail. If this app had to improve
itself, its definition of "correct" would break first, because the same system would write the code and
the tests, and would happily confirm its own assumptions. The guardrail I would add is a small set of
acceptance tests that the agent cannot edit, with human approval for any change to stored data or
permissions.
