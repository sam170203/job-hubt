"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { errorMessage, request, UNAUTHORIZED_EVENT } from "@/lib/http";

type Phase = "loading" | "offline" | "unconfigured" | "signed-out" | "signed-in";

const SignOutContext = createContext<() => void>(() => {});
export const useSignOut = () => useContext(SignOutContext);

/** Shows the app only to someone who is signed in. The API enforces this too. */
export function AuthGate({ children }: { children: React.ReactNode }) {
  const [phase, setPhase] = useState<Phase>("loading");

  const check = useCallback(async () => {
    try {
      const s = await request<{ configured: boolean; authenticated: boolean }>("/api/auth/status");
      setPhase(s.authenticated ? "signed-in" : s.configured ? "signed-out" : "unconfigured");
    } catch {
      setPhase("offline");
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(check, 0);
    const onUnauthorized = () => setPhase("signed-out");
    window.addEventListener(UNAUTHORIZED_EVENT, onUnauthorized);
    return () => {
      clearTimeout(timer);
      window.removeEventListener(UNAUTHORIZED_EVENT, onUnauthorized);
    };
  }, [check]);

  const signOut = useCallback(async () => {
    await request("/api/auth/logout", { method: "POST" }).catch(() => {});
    void check();
  }, [check]);

  if (phase === "signed-in") {
    return <SignOutContext.Provider value={signOut}>{children}</SignOutContext.Provider>;
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-4 font-mono">
      <div className="term-card w-full max-w-[360px] p-6">
        <div className="text-[11px] text-[var(--text-mute)]">
          <span className="text-[var(--acc)]">$</span> jobos login
        </div>
        <h1 className="mt-2 text-[24px] leading-none text-[var(--text)]">career-os</h1>
        <div className="mt-5 text-[12px] leading-relaxed text-[var(--text-dim)]">
          {phase === "loading" && <p role="status">connecting…</p>}
          {phase === "offline" && (
            <div role="alert">
              <p>Cannot reach the JobOS server. Check that it is running.</p>
              <button
                onClick={check}
                className="mt-4 h-9 w-full rounded-[3px] border border-[var(--border-bright)] text-[var(--text)] hover:border-[var(--acc)]/50 hover:text-[var(--acc)]"
              >
                try again
              </button>
            </div>
          )}
          {phase === "unconfigured" && (
            <div>
              <p>No password is set yet. Run this on the server, then reload:</p>
              <code className="mt-3 block rounded-[3px] border border-[var(--border)] bg-[var(--bg)] px-3 py-2 text-[var(--acc)]">
                jobos set-password
              </code>
            </div>
          )}
          {phase === "signed-out" && <LoginForm onDone={() => setPhase("signed-in")} />}
        </div>
      </div>
    </main>
  );
}

function LoginForm({ onDone }: { onDone: () => void }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const password = new FormData(e.currentTarget).get("password");
    setBusy(true);
    setError(null);
    try {
      await request("/api/auth/login", { method: "POST", json: { password } });
      onDone();
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit}>
      <label htmlFor="password" className="block text-[11px] text-[var(--text-mute)]">
        password
      </label>
      <input
        id="password"
        name="password"
        type="password"
        autoComplete="current-password"
        required
        autoFocus
        aria-describedby={error ? "login-error" : undefined}
        className="mt-1.5 h-9 w-full rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg)] px-3 text-[16px] text-[var(--text)] outline-none focus:border-[var(--acc)] sm:text-[13px]"
      />
      {error && (
        <p id="login-error" role="alert" className="mt-2 text-[11.5px] text-[var(--red)]">
          {error}
        </p>
      )}
      <button
        type="submit"
        disabled={busy}
        className="mt-4 h-9 w-full rounded-[3px] border border-[var(--acc)]/50 bg-[rgba(74,222,128,.08)] text-[var(--acc)] hover:bg-[rgba(74,222,128,.14)] disabled:opacity-50"
      >
        {busy ? "signing in…" : "sign in"}
      </button>
    </form>
  );
}
