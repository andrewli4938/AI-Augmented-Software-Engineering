import { useState } from 'react';
import { AlertTriangle, Check, X } from 'lucide-react';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

type Props = {
  eventFull: boolean;
  onSubmit: (values: { name: string; email: string; status: 'yes' | 'no' }) => Promise<void>;
};

type Errors = Partial<Record<'name' | 'email' | 'status' | 'form', string>>;

export default function RsvpForm({ eventFull, onSubmit }: Props) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState<'yes' | 'no' | ''>('');
  const [errors, setErrors] = useState<Errors>({});
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSuccess(false);
    const next: Errors = {};
    if (!name.trim()) next.name = 'Please enter your name.';
    if (!email.trim()) next.email = 'Please enter your email.';
    else if (!EMAIL_RE.test(email.trim())) next.email = 'That email address does not look valid.';
    if (!status) next.status = 'Please choose yes or no.';
    setErrors(next);
    if (Object.keys(next).length > 0) return;

    setSubmitting(true);
    try {
      await onSubmit({ name: name.trim(), email: email.trim(), status: status as 'yes' | 'no' });
      setSuccess(true);
      setStatus('');
    } catch (err) {
      setErrors({ form: err instanceof Error ? err.message : 'Something went wrong. Please try again.' });
    } finally {
      setSubmitting(false);
    }
  };

  // Checked before eventFull: whoever takes the last spot should see their confirmation.
  if (success) {
    return (
      <div className="flex items-start gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3.5">
        <Check className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
        <div>
          <p className="font-semibold text-emerald-800">Your RSVP was saved!</p>
          <p className="mt-0.5 text-sm text-emerald-700">
            You can change your answer any time by using the same email.
          </p>
          <button
            type="button"
            onClick={() => setSuccess(false)}
            className="mt-2 text-sm font-semibold text-emerald-800 underline"
          >
            Change my answer
          </button>
        </div>
      </div>
    );
  }

  if (eventFull && status !== 'no') {
    return (
      <div className="space-y-5">
        <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3.5">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-500" />
          <div>
            <p className="font-semibold text-amber-800">Event full</p>
            <p className="mt-0.5 text-sm text-amber-700">
              All spots are taken. You can still let the host know you can't come — or check back later in case a spot opens up.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setStatus('no')}
          className="w-full rounded-xl border border-stone-200 bg-white px-5 py-2.5 text-sm font-semibold text-stone-700 shadow-sm transition hover:bg-stone-50"
        >
          I can't attend
        </button>
      </div>
    );
  }

  const optionClass = (value: 'yes' | 'no') =>
    `flex flex-1 items-center justify-center gap-2 rounded-xl border px-4 py-3 text-sm font-semibold transition ${
      status === value
        ? value === 'yes'
          ? 'border-emerald-500 bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
          : 'border-red-400 bg-red-50 text-red-600 ring-1 ring-red-100'
        : 'border-stone-200 bg-white text-stone-600 hover:border-stone-300 hover:bg-stone-50'
    }`;

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="rsvp-name" className="mb-1.5 block text-sm font-semibold text-stone-700">Your name</label>
          <input
            id="rsvp-name"
            type="text"
            value={name}
            onChange={(e) => {
              setName(e.target.value);
              setErrors((p) => ({ ...p, name: undefined }));
            }}
            placeholder="Jane Doe"
            className={`w-full rounded-xl border bg-white px-3.5 py-2.5 text-stone-900 placeholder-stone-400 shadow-sm outline-none transition focus:ring-2 ${
              errors.name
                ? 'border-red-300 focus:border-red-400 focus:ring-red-100'
                : 'border-stone-200 focus:border-emerald-500 focus:ring-emerald-100'
            }`}
          />
          {errors.name && <p className="mt-1.5 text-sm text-red-600">{errors.name}</p>}
        </div>
        <div>
          <label htmlFor="rsvp-email" className="mb-1.5 block text-sm font-semibold text-stone-700">Your email</label>
          <input
            id="rsvp-email"
            type="email"
            value={email}
            onChange={(e) => {
              setEmail(e.target.value);
              setErrors((p) => ({ ...p, email: undefined }));
            }}
            placeholder="jane@example.com"
            className={`w-full rounded-xl border bg-white px-3.5 py-2.5 text-stone-900 placeholder-stone-400 shadow-sm outline-none transition focus:ring-2 ${
              errors.email
                ? 'border-red-300 focus:border-red-400 focus:ring-red-100'
                : 'border-stone-200 focus:border-emerald-500 focus:ring-emerald-100'
            }`}
          />
          {errors.email && <p className="mt-1.5 text-sm text-red-600">{errors.email}</p>}
        </div>
      </div>

      <div>
        <p className="mb-1.5 text-sm font-semibold text-stone-700">Will you attend?</p>
        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => {
              if (eventFull) {
                setErrors({ status: 'All spots are taken — the event is full.' });
                return;
              }
              setStatus('yes');
              setErrors((p) => ({ ...p, status: undefined }));
            }}
            className={optionClass('yes')}
          >
            <Check className="h-4 w-4" /> Yes, count me in
          </button>
          <button
            type="button"
            onClick={() => {
              setStatus('no');
              setErrors((p) => ({ ...p, status: undefined }));
            }}
            className={optionClass('no')}
          >
            <X className="h-4 w-4" /> No, I can't come
          </button>
        </div>
        {errors.status && <p className="mt-1.5 text-sm text-red-600">{errors.status}</p>}
      </div>

      {errors.form && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{errors.form}</div>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="w-full rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700 focus:outline-none focus:ring-2 focus:ring-emerald-200 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {submitting ? 'Sending…' : 'Send my RSVP'}
      </button>
    </form>
  );
}
