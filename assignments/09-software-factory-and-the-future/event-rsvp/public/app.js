// Progressive enhancement: every page works without this file. It adds a
// confirmation before deleting and keeps the RSVP counts current.
const POLL_MS = 3000;

for (const form of document.querySelectorAll('form[data-confirm]')) {
  form.addEventListener('submit', (e) => {
    if (!window.confirm(form.dataset.confirm)) e.preventDefault();
  });
}

const counters = [...document.querySelectorAll('[data-count-for]')];

function showCount(counter, { yes, capacity }) {
  const full = yes >= capacity;
  counter.querySelector('[data-yes]').textContent = yes;
  counter.querySelector('[data-capacity]').textContent = capacity;
  const progress = counter.querySelector('progress');
  progress.max = capacity;
  progress.value = yes;

  // On the event page the form sits beside the counter and reacts to it too.
  const form = document.querySelector('[data-rsvp-form]');
  const scopes = form ? [counter, form] : [counter];
  for (const scope of scopes) {
    for (const el of scope.querySelectorAll('[data-when-full]')) el.hidden = !full;
  }
  const yesChoice = form?.querySelector('input[value="yes"]');
  if (yesChoice) {
    yesChoice.disabled = full;
    if (full) yesChoice.checked = false;
  }
}

async function refreshCounts() {
  if (document.hidden) return;
  try {
    const res = await fetch('/api/counts');
    if (!res.ok) return;
    const counts = new Map((await res.json()).map((count) => [String(count.id), count]));
    for (const counter of counters) {
      const count = counts.get(counter.dataset.countFor);
      if (count) showCount(counter, count);
    }
  } catch {
    // Server unreachable: keep the last known counts and try again next tick.
  }
}

if (counters.length) {
  setInterval(refreshCounts, POLL_MS);
  document.addEventListener('visibilitychange', refreshCounts);
}
