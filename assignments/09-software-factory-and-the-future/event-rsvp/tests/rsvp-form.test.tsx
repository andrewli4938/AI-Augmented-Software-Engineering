// @vitest-environment jsdom
import { useState } from 'react';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, test, vi } from 'vitest';
import RsvpForm from '@/components/RsvpForm';

afterEach(cleanup);

async function fillIn(email: string) {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText('Your name'), 'Ana');
  await user.type(screen.getByLabelText('Your email'), email);
  await user.click(screen.getByText('Yes, count me in'));
  await user.click(screen.getByText('Send my RSVP'));
}

test('whoever takes the last spot sees a confirmation, not "Event full"', async () => {
  function Page() {
    const [full, setFull] = useState(false);
    return <RsvpForm eventFull={full} onSubmit={async () => setFull(true)} />;
  }
  render(<Page />);
  await fillIn('ana@example.com');
  expect(await screen.findByText('Your RSVP was saved!')).toBeTruthy();
  expect(screen.queryByText('Event full')).toBeNull();
});

test('a malformed email is explained and not sent', async () => {
  const onSubmit = vi.fn();
  render(<RsvpForm eventFull={false} onSubmit={onSubmit} />);
  await fillIn('nope');
  expect(screen.getByText('That email address does not look valid.')).toBeTruthy();
  expect(onSubmit).not.toHaveBeenCalled();
});
