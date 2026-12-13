import { useEffect, useState } from 'react';
import { CalendarDays, MapPin, Plus, Users } from 'lucide-react';
import { supabase, type EventRow, type RsvpRow } from '@/lib/supabase';

type EventWithCounts = EventRow & { yesCount: number; totalCount: number };

const dateTimeFmt = new Intl.DateTimeFormat(undefined, {
  weekday: 'short',
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
});

export default function EventsList({ onOpen, onCreate }: { onOpen: (id: string) => void; onCreate: () => void }) {
  const [events, setEvents] = useState<EventWithCounts[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const { data, error: err } = await supabase
        .from('events')
        .select('*, rsvps(id, status)')
        .order('starts_at', { ascending: true });
      if (cancelled) return;
      if (err) {
        setError('We could not load the events. Please refresh the page to try again.');
        setLoading(false);
        return;
      }
      setEvents(
        (data ?? []).map((e) => {
          const rsvps = (e.rsvps ?? []) as Pick<RsvpRow, 'status'>[];
          return {
            ...e,
            rsvps: undefined,
            yesCount: rsvps.filter((r) => r.status === 'yes').length,
            totalCount: rsvps.length,
          } as unknown as EventWithCounts;
        })
      );
      setLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-10 sm:py-14">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-stone-900 sm:text-4xl">Upcoming events</h1>
          <p className="mt-2 text-stone-500">Pick an event to see details and send your RSVP.</p>
        </div>
        <button
          onClick={onCreate}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700 focus:outline-none focus:ring-2 focus:ring-emerald-200"
        >
          <Plus className="h-4 w-4" /> Create event
        </button>
      </div>

      {loading && (
        <div className="mt-10 grid gap-5 sm:grid-cols-2">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="h-44 animate-pulse rounded-2xl bg-stone-200/70" />
          ))}
        </div>
      )}

      {error && (
        <div className="mt-10 rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-sm text-red-700">{error}</div>
      )}

      {!loading && !error && events.length === 0 && (
        <div className="mt-10 rounded-2xl border border-dashed border-stone-300 bg-white px-6 py-14 text-center">
          <CalendarDays className="mx-auto h-10 w-10 text-stone-300" />
          <p className="mt-4 font-semibold text-stone-700">No events yet</p>
          <p className="mt-1 text-sm text-stone-500">Create your first event and start collecting RSVPs.</p>
          <button
            onClick={onCreate}
            className="mt-6 inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700"
          >
            <Plus className="h-4 w-4" /> Create event
          </button>
        </div>
      )}

      {!loading && !error && events.length > 0 && (
        <ul className="mt-8 grid gap-5 sm:grid-cols-2">
          {events.map((event, i) => {
            const isFull = event.yesCount >= event.capacity;
            const pct = event.capacity > 0 ? Math.min(100, Math.round((event.yesCount / event.capacity) * 100)) : 0;
            return (
              <li
                key={event.id}
                className="animate-fade-up rounded-2xl border border-stone-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
                style={{ animationDelay: `${Math.min(i, 8) * 50}ms` }}
              >
                <button onClick={() => onOpen(event.id)} className="block w-full text-left">
                  <h2 className="text-lg font-bold text-stone-900 hover:text-emerald-700">{event.title}</h2>
                  <div className="mt-2.5 space-y-1.5 text-sm text-stone-500">
                    <p className="flex items-center gap-2">
                      <CalendarDays className="h-4 w-4 shrink-0 text-stone-400" />
                      {dateTimeFmt.format(new Date(event.starts_at))}
                    </p>
                    <p className="flex items-center gap-2">
                      <MapPin className="h-4 w-4 shrink-0 text-stone-400" />
                      {event.location}
                    </p>
                  </div>
                </button>
                <div className="mt-4">
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-1.5 font-semibold text-stone-700">
                      <Users className="h-4 w-4 text-stone-400" />
                      {event.yesCount} going
                    </span>
                    <span className={`font-semibold ${isFull ? 'text-amber-600' : 'text-stone-500'}`}>
                      {isFull ? 'Event full' : `${event.capacity - event.yesCount} spots left`}
                    </span>
                  </div>
                  <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-stone-100">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${isFull ? 'bg-amber-500' : 'bg-emerald-500'}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
