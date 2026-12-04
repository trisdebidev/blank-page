import { useEffect, useState, type FormEvent } from 'react';
import { ApiError } from '../api/client';
import { listProfiles } from '../api/profiles';
import { getSession, login, logout, type Profile } from '../api/session';

function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
}

export default function HelloWorld() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [ready, setReady] = useState(false);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    getSession()
      .then(async (signedIn) => {
        const listed = await listProfiles();
        if (!active) {
          return;
        }
        setProfile(signedIn);
        setProfiles(listed.profiles);
      })
      .catch((caught) => {
        if (!active || isUnauthorized(caught)) {
          return;
        }
        setError(caught instanceof Error ? caught.message : 'Could not reach the server');
      })
      .finally(() => {
        if (active) {
          setReady(true);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  function signedOut() {
    setProfile(null);
    setProfiles([]);
    setEmail('');
    setPassword('');
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      const signedIn = await login(email, password);
      const listed = await listProfiles();
      setProfile(signedIn);
      setProfiles(listed.profiles);
      setEmail('');
      setPassword('');
    } catch (caught) {
      if (isUnauthorized(caught)) {
        signedOut();
      }
      setError(caught instanceof Error ? caught.message : 'Could not reach the server');
    } finally {
      setBusy(false);
    }
  }

  async function onSignOut() {
    setBusy(true);
    setError('');
    try {
      await logout();
    } catch (caught) {
      if (!isUnauthorized(caught)) {
        setError(caught instanceof Error ? caught.message : 'Could not reach the server');
        setBusy(false);
        return;
      }
    }
    signedOut();
    setBusy(false);
  }

  if (profile) {
    return (
      <section className="flex w-full max-w-sm flex-col gap-4 p-6">
        <h1 className="text-2xl">Hello world</h1>
        <p className="text-sm">Signed in as {profile.email}</p>
        <ul className="flex flex-col gap-1 text-sm">
          {profiles.map((row) => (
            <li key={row.unique_identifier}>
              {row.firstname} {row.lastname} ({row.email})
            </li>
          ))}
        </ul>
        <button
          type="button"
          onClick={onSignOut}
          disabled={busy}
          className="w-fit border border-neutral-300 px-3 py-1 text-sm"
        >
          Sign out
        </button>
        {error && <p className="text-sm">{error}</p>}
      </section>
    );
  }

  return (
    <form onSubmit={onSubmit} className="flex w-full max-w-sm flex-col gap-4 p-6">
      <h1 className="text-2xl">Hello world</h1>
      {import.meta.env.DEV && <p className="text-sm">Dev login: hello@localhost / hello</p>}
      <label className="flex flex-col gap-1 text-sm">
        Email
        <input
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          autoComplete="username"
          className="border border-neutral-300 px-2 py-1"
        />
      </label>
      <label className="flex flex-col gap-1 text-sm">
        Password
        <input
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          autoComplete="current-password"
          className="border border-neutral-300 px-2 py-1"
        />
      </label>
      <button
        type="submit"
        disabled={!ready || busy}
        className="w-fit border border-neutral-300 px-3 py-1 text-sm"
      >
        Sign in
      </button>
      {error && <p className="text-sm">{error}</p>}
    </form>
  );
}
