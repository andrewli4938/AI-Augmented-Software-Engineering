import { useCallback, useEffect, useState } from 'react';
import { ArrowLeft, CalendarDays, MapPin, Pencil, Trash2, UserCheck } from 'lucide-react';
import EventForm from '@/components/EventForm';
import RsvpForm from '@/components/RsvpForm';
import { supabase, type EventRow, type RsvpRow } from '@/lib/supabase';

const dateTimeFmt = new Intl.DateTimeFormat(undefined, {
  weekday: 'long',
  month: 'long',
  day: 'numeric',
  year: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
});

type Props = {
  eventId: string;
  onBack: () => void;
  onDeleted: () => void;
};

export default function EventDetail({ eventId, onBack, onDeleted }: Props) {
  const [event, setEvent] = useState<EventRow | null>(null);
  const [rsvps, setRsvps] = useState<RsvpRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [mode, setMode] = useState<'view' | 'edit'>('view');
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    const { data: eventData, error: eventErr } = await supabase
      .from('events')
      .select('*')
      .eq('id', eventId)
      .maybeSingle();
    if (eventErr || !eventData) {
      setError("We couldn't find this event. It may have been removed.");
      setLoading(false);
      return;
    }
    setEvent(eventData);
    const { data: rsvpRows } = await supabase
      .from('rsvps')
      .select('*')
      .eq('event_id', eventId)
      .order('created_at', { ascending: false });
    setRsvps(rsvpRows ?? []);
    setLoading(false);
  }, [eventId]);

  useEffect(() => {
    setLoading(true);
    setError('');
    setMode('view');
    setConfirmingDelete(false);
    load();
  }, [load]);

  if (loading) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10">
        <div className="h-80 animate-pulse rounded-2xl bg-stone-200/70" />
      </div>
    );
  }

  if (error || !event) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-10">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-2 text-sm font-semibold text-stone-600 transition hover:text-stone-900"
        >
          <ArrowLeft className="h-4 w-4" /> All events
        </button>
        <div className="mt-6 rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-sm text-red-700">{error}</div>
      </div>
    );
  }

  const yesCount = rsvps.filter((r) => r.status === 'yes').length;
  const isFull = yesCount >= event.capacity;

  const handleRsvp = async (values: { name: string; email: string; status: 'yes' | 'no' }) => {
    const { error: rsvpErr } = await supabase.from('rsvps').upsert(
      {
        event_id: event.id,
        attendee_name: values.name,
        attendee_email: values.email.toLowerCase(),
        status: values.status,
      },
      { onConflict: 'event_id,attendee_email' }
    );
    if (rsvpErr) {
      throw new Error('Your RSVP could not be saved. Please try again in a moment.');
    }
    await load();
  };

  const handleDelete = async () => {
    setDeleting(true);
    const { error: delErr } = await supabase.from('events').delete().eq('id', event.id);
    if (delErr) {
      setDeleting(false);
      setConfirmingDelete(false);
      setError('The event could not be deleted. Please try again.');
      return;
    }
    onDeleted();
  };

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-10">
      <button
        onClick={onBack}
        className="inline-flex items-center gap-2 text-sm font-semibold text-stone-600 transition hover:text-stone-900"
      >
        <ArrowLeft className="h-4 w-4" /> All events
      </button>

      {mode === 'edit' && event ? (
        <div className="mt-6 rounded-2xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
          <h1 className="mb-6 text-2xl font-extrabold tracking-tight text-stone-900">Edit event</h1>
          <EventForm
            event={event}
            onSaved={async () => {
              setMode('view');
              await load();
            }}
            onCancel={() => setMode('view')}
          />
        </div>
      ) : (
        <div className="mt-6 animate-fade-up rounded-2xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div>
              <h1 className="text-3xl font-extrabold tracking-tight text-stone-900">{event.title}</h1>
              <div className="mt-3 space-y-1.5 text-sm text-stone-500">
                <p className="flex items-center gap-2">
                  <CalendarDays className="h-4 w-4 shrink-0 text-stone-400" />
                  {dateTimeFmt.format(new Date(event.starts_at))}
                </p>
                <p className="flex items-center gap-2">
                  <MapPin className="h-4 w-4 shrink-0 text-stone-400" />
                  {event.location}
                </p>
              </div>
            </div>
            <div className="flex shrink-0 gap-2">
              <button
                onClick={() => setMode('edit')}
                className="inline-flex items-center gap-1.5 rounded-xl border border-stone-200 bg-white px-3.5 py-2 text-sm font-semibold text-stone-700 shadow-sm transition hover:bg-stone-50"
              >
                <Pencil className="h-4 w-4" /> Edit
              </button>
              {confirmingDelete ? (
                <div className="flex items-center gap-2">
                  <button
                    onClick={handleDelete}
                    disabled={deleting}
                    className="rounded-xl bg-red-600 px-3.5 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-red-700 disabled:opacity-60"
                  >
                    {deleting ? 'Deleting…' : 'Confirm'}
                  </button>
                  <button
                    onClick={() => setConfirmingDelete(false)}
                    className="rounded-xl border border-stone-200 bg-white px-3.5 py-2 text-sm font-semibold text-stone-700 shadow-sm transition hover:bg-stone-50"
                  >
                    Keep
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => setConfirmingDelete(true)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-stone-200 bg-white px-3.5 py-2 text-sm font-semibold text-red-600 shadow-sm transition hover:bg-red-50"
                >
                  <Trash2 className="h-4 w-4" /> Delete
                </button>
              )}
            </div>
          </div>

          {event.description && <p className="mt-5 leading-relaxed text-stone-600">{event.description}</p>}

          <div className="mt-6 rounded-2xl border border-stone-100 bg-stone-50 p-5">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-sm font-semibold text-stone-700">
                <UserCheck className="h-4 w-4 text-stone-400" />
                {yesCount} of {event.capacity} spots filled
              </span>
              {isFull && (
                <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-bold uppercase tracking-wide text-amber-700">
                  Event full
                </span>
              )}
            </div>
            <div className="mt-2.5 h-2 overflow-hidden rounded-full bg-stone-200">
              <div
                className={`h-full rounded-full transition-all duration-500 ${isFull ? 'bg-amber-500' : 'bg-emerald-500'}`}
                style={{
                  width: `${event.capacity > 0 ? Math.min(100, Math.round((yesCount / event.capacity) * 100)) : 0}%`,
                }}
              />
            </div>
          </div>

          <div className="mt-8 border-t border-stone-100 pt-8">
            <h2 className="text-xl font-bold text-stone-900">RSVP to this event</h2>
            <p className="mt-1 text-sm text-stone-500">
              {isFull
                ? 'All spots are taken, but you can still let the host know your plans.'
                : 'Let us know if you can make it. Returning? Use the same email to update your answer.'}
            </p>
            <div className="mt-5">
              <RsvpForm eventFull={isFull} onSubmit={handleRsvp} />
            </div>
          </div>

          {rsvps.length > 0 && (
            <div className="mt-8 border-t border-stone-100 pt-8">
              <h2 className="text-lg font-bold text-stone-900">
                Who's coming <span className="ml-1 text-sm font-semibold text-stone-400">({rsvps.length} responses)</span>
              </h2>
              <ul className="mt-4 divide-y divide-stone-100">
                {rsvps.map((r) => (
                  <li key={r.id} className="flex items-center justify-between py-3">
                    <div>
                      <p className="font-semibold text-stone-800">{r.attendee_name}</p>
                      <p className="text-sm text-stone-500">{r.attendee_email}</p>
                    </div>
                    <span
                      className={`rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wide ${
                        r.status === 'yes' ? 'bg-emerald-100 text-emerald-700' : 'bg-stone-200 text-stone-600'
                      }`}
                    >
                      {r.status === 'yes' ? 'Going' : 'Not going'}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

