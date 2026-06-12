"use client";

import Link from "next/link";
import { useAuth } from "@/lib/auth";

function Logo() {
  return (
    <span className="flex items-center gap-2">
      <svg width="26" height="26" viewBox="0 0 64 64" aria-hidden>
        <rect width="64" height="64" rx="16" fill="#016BFD" />
        <path d="M20 30h24v13a3 3 0 0 1-3 3H23a3 3 0 0 1-3-3V30Z" fill="#fff" fillOpacity="0.95" />
        <rect x="18" y="24" width="28" height="8" rx="2.5" fill="#fff" />
        <rect x="29.5" y="24" width="5" height="22" rx="1" fill="#016BFD" />
        <path d="M32 24c-3-7-11-6-11-1 0 3 5 3.5 11 1Z" fill="#fff" />
        <path d="M32 24c3-7 11-6 11-1 0 3-5 3.5-11 1Z" fill="#fff" />
        <circle cx="32" cy="23" r="2.6" fill="#016BFD" />
      </svg>
      <span className="text-lg font-extrabold tracking-tight">
        Gift<span className="text-brand">Well</span>
      </span>
    </span>
  );
}

export function Nav() {
  const { user, logout } = useAuth();

  return (
    <header className="sticky top-0 z-30 border-b border-ink/10 bg-white/80 backdrop-blur">
      <nav className="mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-3.5">
        <Link href="/">
          <Logo />
        </Link>
        <div className="flex items-center gap-1.5 text-sm">
          {user ? (
            <>
              <Link href="/saved" className="btn-ghost">
                Saved
              </Link>
              <Link href="/history" className="btn-ghost">
                History
              </Link>
              {user.is_admin && (
                <Link href="/admin" className="btn-ghost">
                  Admin
                </Link>
              )}
              <button onClick={logout} className="btn-ghost">
                Log out
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="btn-ghost">
                Log in
              </Link>
              <Link href="/signup" className="btn-primary">
                Sign up
              </Link>
            </>
          )}
        </div>
      </nav>
    </header>
  );
}
