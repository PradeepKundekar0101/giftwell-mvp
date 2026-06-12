"use client";

import Link from "next/link";
import { useAuth } from "@/lib/auth";

export function Nav() {
  const { user, logout } = useAuth();

  return (
    <header className="border-b border-ink/10 bg-cream/80 backdrop-blur">
      <nav className="mx-auto flex w-full max-w-5xl items-center justify-between px-4 py-4">
        <Link href="/" className="text-xl font-semibold tracking-tight">
          Gift<span className="text-rose">Well</span>
        </Link>
        <div className="flex items-center gap-2 text-sm">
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
