import { useState } from 'react';
import { CalendarHeart } from 'lucide-react';
import EventForm from '@/components/EventForm';
import EventsList from '@/pages/EventsList';
import EventDetail from '@/pages/EventDetail';

type Route = { name: 'list' } | { name: 'create' } | { name: 'detail'; eventId: string };

export default function App() {
  const [route, setRoute] = useState<Route>({ name: 'list' });
  const [listKey, setListKey] = useState(0);

  const goToList = () => {
    setListKey((k) => k + 1);
    setRoute({ name: 'list' });
  };

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-stone-200/80 bg-white/80 backdrop-blur">
        <div className="mx-auto flex w-full max-w-5xl items-center gap-3 px-4 py-4">
          <button onClick={goToList} className="flex items-center gap-2.5 transition hover:opacity-80">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-600 text-white shadow-sm">
              <CalendarHeart className="h-5 w-5" />
            </span>
            <span className="text-lg font-extrabold tracking-tight text-stone-900">Evently</span>
          </button>
        </div>
      </header>

      <main>
        {route.name === 'list' && (
          <EventsList key={listKey} onOpen={(eventId) => setRoute({ name: 'detail', eventId })} onCreate={() => setRoute({ name: 'create' })} />
        )}
        {route.name === 'create' && (
          <div className="mx-auto w-full max-w-2xl px-4 py-10">
            <div className="animate-fade-up rounded-2xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8">
              <h1 className="text-2xl font-extrabold tracking-tight text-stone-900">Create a new event</h1>
              <p className="mt-1.5 text-sm text-stone-500">Fill in the details below — attendees can RSVP right away.</p>
              <div className="mt-6">
                <EventForm onSaved={goToList} onCancel={goToList} />
              </div>
            </div>
          </div>
        )}
        {route.name === 'detail' && (
          <EventDetail eventId={route.eventId} onBack={goToList} onDeleted={goToList} />
        )}
      </main>

      <footer className="pb-10 text-center text-sm text-stone-400">Evently — simple event RSVPs</footer>
    </div>
  );
}
