import type { Metadata } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/lib/auth";
import { Nav } from "@/components/Nav";

const sans = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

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
    <html lang="en" className={sans.variable}>
      <body className="min-h-screen bg-white font-sans">
        <AuthProvider>
          <Nav />
          <main className="mx-auto w-full max-w-6xl px-4 pb-24 pt-8">
            {children}
          </main>
        </AuthProvider>
      </body>
    </html>
  );
}
