import { api } from './client';
import type { Profile } from './session';

export function listProfiles() {
  return api<{ profiles: Profile[] }>('/api/v1/profiles/');
}
