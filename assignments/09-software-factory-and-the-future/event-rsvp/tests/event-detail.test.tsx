// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';

const { rpc, state } = vi.hoisted(() => ({ rpc: vi.fn(), state: { rsvps: [] as object[] } }));
const event = { id: 'e1', title: 'Party', description: null, starts_at: '2030-01-01T18:00:00Z', location: 'Here', capacity: 1 };

vi.mock('@/lib/supabase', () => ({
  supabase: {
    rpc,
    from: (table: string) => ({
      select: () => ({
        eq: () => ({
          maybeSingle: async () => ({ data: event, error: null }),
          order: async () => ({ data: table === 'rsvps' ? state.rsvps : [], error: null }),
        }),
      }),
    }),
  },
}));

import EventDetail from '@/pages/EventDetail';

const ben = { id: 'r1', event_id: 'e1', attendee_name: 'Ben', status: 'yes', created_at: '' };

afterEach(() => {
  cleanup();
  rpc.mockReset();
  state.rsvps = [];
});

async function rsvpYes() {
  const user = userEvent.setup();
  render(<EventDetail eventId="e1" onBack={() => {}} onDeleted={() => {}} />);
  await user.type(await screen.findByLabelText('Your name'), 'Ana');
  await user.type(screen.getByLabelText('Your email'), 'ana@example.com');
  await user.click(screen.getByText('Yes, count me in'));
  await user.click(screen.getByText('Send my RSVP'));
}

test('saves through submit_rsvp and refreshes the count', async () => {
  rpc.mockImplementation(async () => {
    state.rsvps = [{ ...ben, attendee_name: 'Ana' }];
    return { error: null };
  });
  await rsvpYes();
  expect(await screen.findByText('Your RSVP was saved!')).toBeTruthy();
  expect(screen.getByText('1 of 1 spots filled')).toBeTruthy();
  expect(rpc).toHaveBeenCalledWith('submit_rsvp', {
    p_event_id: 'e1', p_name: 'Ana', p_email: 'ana@example.com', p_status: 'yes',
  });
});

test('if someone else takes the last spot first, the page updates to full', async () => {
  rpc.mockImplementation(async () => {
    state.rsvps = [ben];
    return { error: { message: 'event_full' } };
  });
  await rsvpYes();
  expect(await screen.findByText('1 of 1 spots filled')).toBeTruthy();
  expect(screen.queryByText('Your RSVP was saved!')).toBeNull();
  expect(screen.getAllByText('Event full').length).toBeGreaterThan(0);
});
