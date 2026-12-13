# Week 9 writeup: generate and critique

Andrew Li. Generator: bolt.new. Review and fixes: Claude Code, by hand rather than by re-prompting Bolt.

## Prompts and iterations

One prompt, with no follow-ups: the app spec in [`starter/PROMPT.md`](../starter/PROMPT.md). All later fixes were
made in the code, not by re-prompting Bolt.

## What Bolt got right

The exported app built and passed its type check without changes. It had every screen in the spec, clear
validation messages, and a sensible database design, including one RSVP per email for each event.

Commit `c893737` is the export, unmodified except that `.env` is left out. Commit `3aeabcc` has the fixes.

## Issues found and fixed

I reproduced the first three on the exported code before changing anything.

| # | Problem | Evidence in the export | Fix |
|---|---|---|---|
| 1 | **Events could be overbooked.** Capacity was enforced only by hiding the "yes" button. | An event with capacity 1 accepted two "yes" RSVPs. | `submit_rsvp` checks capacity in the database and locks the event, so two people cannot both take the last spot. |
| 2 | **Attendee data was public.** The key that ships in the page could read and delete every RSVP. | As an anonymous visitor I read both emails, then deleted both RSVPs. | Emails can no longer be read through the public key or seen on the page, and RSVPs can only be written through `submit_rsvp`. |
| 3 | **The last person in was told "Event full".** The full message was checked before the success message. | After taking the last spot, the form showed "Event full… All spots are taken". | The confirmation is checked first, and now has a "Change my answer" button. |
| 4 | Capacity could be lowered below the number already going. | Nothing in the form or database prevented it. | A database trigger refuses it, and the form explains why. |
| 5 | The form said "0 is allowed" for capacity, then rejected 0. | `validateEvent` in `EventForm.tsx` | Corrected the message. |
| 6 | 14 packages had known vulnerabilities, and there was no README or tests. | `npm audit` | Updated packages (now 0), and added both. |

Issue 1 is the most telling. A comment in Bolt's own migration says capacity "is handled in the application
layer by counting confirmed RSVPs before submitting". The submit code did no such check.

**Testing:** 14 tests pass. Ten run the real migrations in an in-memory Postgres as an anonymous visitor, and
four cover the form and event page. Not tested: the fixed app against a live Supabase project, and two
truly simultaneous RSVPs (the in-memory database has a single connection).

**Left alone:** there is no sign-in, so anyone can still edit or delete events. Fixing that means adding
accounts, which the spec does not ask for. The README lists this and the other known limits.

## What you learned

Generating the app was much faster than building it by hand, but the time moved into checking it. The
screens looked finished, and the serious problems were only visible by going around them and using the
database the way an attacker would. Bolt also described a capacity check that did not exist, so its notes
need checking as much as its code. If this app had to improve itself, I think its data rules would break
first: a change could reopen public access while every screen still looked right. The guardrail I would add
is the database tests, run automatically, with a person approving any change to the migrations or the tests.
