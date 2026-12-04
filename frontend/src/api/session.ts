import { api } from './client';

export type Profile = {
  id: number;
  unique_identifier: string;
  email: string;
  firstname: string;
  lastname: string;
  status: string;
  created_at: string;
};

export function getSession() {
  return api<Profile>('/api/v1/session/');
}

export function login(email: string, password: string) {
  return api<Profile>('/api/v1/session/', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export function logout() {
  return api<void>('/api/v1/session/', { method: 'DELETE' });
}
