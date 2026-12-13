/*
# Enforce capacity in the database and protect attendee data

The first migration let anyone holding the public (anon) key read every attendee's
email, change or delete any RSVP, and add "yes" RSVPs past an event's capacity.

1. RSVPs can only be written through submit_rsvp(), which checks capacity while
   holding a lock on the event, so two people cannot both take the last spot.
2. attendee_email is no longer readable through the public API.
3. An event's capacity cannot be lowered below the number of people already going.

Events themselves can still be created, edited and deleted by anyone, because the app
has no sign-in.
*/

DROP POLICY IF EXISTS "Public insert rsvps" ON rsvps;
DROP POLICY IF EXISTS "Public update rsvps" ON rsvps;
DROP POLICY IF EXISTS "Public delete rsvps" ON rsvps;

REVOKE ALL ON rsvps FROM anon, authenticated;
GRANT SELECT (id, event_id, attendee_name, status, created_at) ON rsvps TO anon, authenticated;

CREATE OR REPLACE FUNCTION submit_rsvp(p_event_id uuid, p_name text, p_email text, p_status text)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
  v_name text := btrim(coalesce(p_name, ''));
  v_email text := lower(btrim(coalesce(p_email, '')));
  v_capacity integer;
  v_taken integer;
BEGIN
  IF v_name = '' OR v_email !~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]{2,}$'
     OR p_status IS NULL OR p_status NOT IN ('yes', 'no') THEN
    RAISE EXCEPTION 'invalid_rsvp';
  END IF;

  -- The lock makes simultaneous RSVPs for one event wait for each other.
  SELECT capacity INTO v_capacity FROM public.events WHERE id = p_event_id FOR UPDATE;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'event_not_found';
  END IF;

  IF p_status = 'yes' THEN
    -- Skip this person's own RSVP, so someone already going can resubmit.
    SELECT count(*) INTO v_taken FROM public.rsvps
    WHERE event_id = p_event_id AND status = 'yes' AND attendee_email <> v_email;
    IF v_taken >= v_capacity THEN
      RAISE EXCEPTION 'event_full';
    END IF;
  END IF;

  INSERT INTO public.rsvps (event_id, attendee_name, attendee_email, status)
  VALUES (p_event_id, v_name, v_email, p_status)
  ON CONFLICT (event_id, attendee_email)
  DO UPDATE SET attendee_name = excluded.attendee_name, status = excluded.status;
END;
$$;

REVOKE ALL ON FUNCTION submit_rsvp(uuid, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION submit_rsvp(uuid, text, text, text) TO anon, authenticated;

CREATE OR REPLACE FUNCTION check_event_capacity()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN
  IF NEW.capacity < OLD.capacity AND NEW.capacity < (
    SELECT count(*) FROM public.rsvps WHERE event_id = NEW.id AND status = 'yes'
  ) THEN
    RAISE EXCEPTION 'capacity_below_attendance';
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS events_check_capacity ON events;
CREATE TRIGGER events_check_capacity BEFORE UPDATE OF capacity ON events
FOR EACH ROW EXECUTE FUNCTION check_event_capacity();
