import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '../api/client';
import { listProfiles } from '../api/profiles';
import { getSession, login } from '../api/session';
import App from '../App';

vi.mock('../api/session', () => ({
  getSession: vi.fn(),
  login: vi.fn(),
  logout: vi.fn(),
}));

vi.mock('../api/profiles', () => ({
  listProfiles: vi.fn(),
}));

describe('App', () => {
  beforeEach(() => {
    vi.mocked(getSession).mockRejectedValue(new ApiError(401, 'Not signed in'));
    vi.mocked(login).mockResolvedValue({
      id: 1,
      unique_identifier: '11111111-1111-4111-8111-111111111111',
      email: 'hello@localhost',
      firstname: 'Hello',
      lastname: 'World',
      status: 'active',
      created_at: '2026-12-01 00:00:00',
    });
    vi.mocked(listProfiles).mockResolvedValue({ profiles: [] });
  });

  it('signs in through the session api', async () => {
    render(<App />);

    expect(screen.getByLabelText('Email')).toHaveValue('');
    expect(screen.getByLabelText('Password')).toHaveValue('');
    expect(screen.getByText('Dev login: hello@localhost / hello')).toBeTruthy();

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Sign in' })).not.toBeDisabled();
    });

    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'hello@localhost' } });
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'hello' } });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

    await waitFor(() => {
      expect(login).toHaveBeenCalledWith('hello@localhost', 'hello');
    });
  });
});
