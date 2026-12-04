import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AetherInterview — Autonomous AI Interview Platform",
  description: "Adaptive, evidence-based AI technical and behavioral interviews.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-zinc-950 text-zinc-100 antialiased">
        {children}
      </body>
    </html>
  );
}
