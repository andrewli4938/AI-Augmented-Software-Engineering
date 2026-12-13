import type { ChangeEvent, FormEvent } from 'react';
import { useEffect, useState } from 'react';
import { CalendarDays, MapPin, Users } from 'lucide-react';
import { supabase, type EventRow } from '@/lib/supabase';

const EMPTY = {
  title: '',
  description: '',
  startsAt: '',
  location: '',
  capacity: '',
};

type FormValues = typeof EMPTY;

type Props = {
  event?: EventRow;
  onSaved: () => void;
  onCancel: () => void;
};

function toFormValues(event: EventRow): FormValues {
  const pad = (n: number) => String(n).padStart(2, '0');
  const d = new Date(event.starts_at);
  const local = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
  return {
    title: event.title,
    description: event.description ?? '',
    startsAt: local,
    location: event.location,
    capacity: String(event.capacity),
  };
}

function validateEvent(values: FormValues): Record<string, string> {
  const errors: Record<string, string> = {};
  if (!values.title.trim()) errors.title = 'Please give your event a title.';
  if (!values.startsAt) {
    errors.startsAt = 'Please pick a date and time.';
  } else if (Number.isNaN(new Date(values.startsAt).getTime())) {
    errors.startsAt = 'That date and time does not look valid.';
  }
  if (!values.location.trim()) errors.location = 'Please add a location.';
  const cap = Number(values.capacity);
  if (!values.capacity.trim()) {
    errors.capacity = 'Please set a capacity.';
  } else if (!Number.isInteger(cap) || cap < 1 || cap > 100000) {
    errors.capacity = 'Capacity must be a whole number between 1 and 100,000.';
  }
  return errors;
}

export default function EventForm({ event, onSaved, onCancel }: Props) {
  const [values, setValues] = useState<FormValues>(event ? toFormValues(event) : EMPTY);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');

  useEffect(() => {
    setValues(event ? toFormValues(event) : EMPTY);
    setErrors({});
    setFormError('');
  }, [event]);

  const setField = (field: keyof FormValues) => (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    setValues((v) => ({ ...v, [field]: e.target.value }));
    setErrors((prev) => {
      if (!prev[field]) return prev;
      const next = { ...prev };
      delete next[field];
      return next;
    });
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const found = validateEvent(values);
    if (Object.keys(found).length > 0) {
      setErrors(found);
      return;
    }
    setSaving(true);
    setFormError('');

    const payload = {
      title: values.title.trim(),
      description: values.description.trim() || null,
      starts_at: new Date(values.startsAt).toISOString(),
      location: values.location.trim(),
      capacity: Number(values.capacity),
    };

    const request = event
      ? supabase.from('events').update(payload).eq('id', event.id)
      : supabase.from('events').insert(payload);

    const { error } = await request;
    if (error) {
      if (error.message === 'capacity_below_attendance') {
        setErrors({ capacity: 'More people than that are already going. Please choose a higher number.' });
      } else {
        setFormError('Something went wrong while saving. Please try again.');
      }
      setSaving(false);
      return;
    }
    setSaving(false);
    onSaved();
  };

  const labelClass = 'block text-sm font-semibold text-stone-700 mb-1.5';
  const inputClass = (field: string) =>
    `w-full rounded-xl border bg-white px-3.5 py-2.5 text-stone-900 placeholder-stone-400 shadow-sm outline-none transition focus:ring-2 ${
      errors[field]
        ? 'border-red-300 focus:border-red-400 focus:ring-red-100'
        : 'border-stone-200 focus:border-emerald-500 focus:ring-emerald-100'
    }`;
  const errorText = (field: string) =>
    errors[field] ? <p className="mt-1.5 text-sm text-red-600">{errors[field]}</p> : null;

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-5">
      <div>
        <label htmlFor="title" className={labelClass}>Event title</label>
        <input
          id="title"
          type="text"
          value={values.title}
          onChange={setField('title')}
          placeholder="Summer rooftop party"
          className={inputClass('title')}
        />
        {errorText('title')}
      </div>

      <div>
        <label htmlFor="description" className={labelClass}>Description <span className="font-normal text-stone-400">(optional)</span></label>
        <textarea
          id="description"
          value={values.description}
          onChange={setField('description')}
          rows={3}
          placeholder="What should attendees know?"
          className={`${inputClass('description')} resize-y`}
        />
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="startsAt" className={labelClass}>
            <CalendarDays className="mr-1.5 inline-block h-4 w-4 text-stone-400" />
            Date and time
          </label>
          <input
            id="startsAt"
            type="datetime-local"
            value={values.startsAt}
            onChange={setField('startsAt')}
            className={inputClass('startsAt')}
          />
          {errorText('startsAt')}
        </div>
        <div>
          <label htmlFor="capacity" className={labelClass}>
            <Users className="mr-1.5 inline-block h-4 w-4 text-stone-400" />
            Capacity
          </label>
          <input
            id="capacity"
            type="number"
            min={1}
            step={1}
            value={values.capacity}
            onChange={setField('capacity')}
            placeholder="50"
            className={inputClass('capacity')}
          />
          {errorText('capacity')}
        </div>
      </div>

      <div>
        <label htmlFor="location" className={labelClass}>
          <MapPin className="mr-1.5 inline-block h-4 w-4 text-stone-400" />
          Location
        </label>
        <input
          id="location"
          type="text"
          value={values.location}
          onChange={setField('location')}
          placeholder="123 Main St, Springfield"
          className={inputClass('location')}
        />
        {errorText('location')}
      </div>

      {formError && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{formError}</div>
      )}

      <div className="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
        <button
          type="button"
          onClick={onCancel}
          className="rounded-xl border border-stone-200 bg-white px-5 py-2.5 text-sm font-semibold text-stone-700 shadow-sm transition hover:bg-stone-50"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={saving}
          className="rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700 focus:outline-none focus:ring-2 focus:ring-emerald-200 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {saving ? 'Saving…' : event ? 'Save changes' : 'Create event'}
        </button>
      </div>
    </form>
  );
}
