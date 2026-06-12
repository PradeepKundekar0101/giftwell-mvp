import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/lib/auth";
import { Nav } from "@/components/Nav";

export const metadata: Metadata = {
  title: "GiftWell — Thoughtful gifts, curated for the people you love",
  description:
    "AI-curated gift recommendations based on who you're shopping for, the occasion, and your budget.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen">
        <AuthProvider>
          <Nav />
          <main className="mx-auto w-full max-w-5xl px-4 pb-20 pt-8">
            {children}
          </main>
        </AuthProvider>
      </body>
    </html>
  );
}
