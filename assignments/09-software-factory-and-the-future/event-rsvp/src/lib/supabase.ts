import { createClient } from '@supabase/supabase-js';

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;

export const supabase = createClient(supabaseUrl, supabaseAnonKey);

export type EventRow = {
  id: string;
  title: string;
  description: string | null;
  starts_at: string;
  location: string;
  capacity: number;
  created_at: string;
  updated_at: string;
};

export type RsvpRow = {
  id: string;
  event_id: string;
  attendee_name: string;
  attendee_email: string;
  status: 'yes' | 'no';
  created_at: string;
};
