import type { Metadata } from "next";
import "./globals.css";
import { Nav, Footer } from "../components/ui";

export const metadata: Metadata = {
  title: "LeftToCure, Design proteins. Prove they work.",
  description: "Open platform for de novo mini-protein binders. Every design gets a public audit. Only wet lab results earn a verified badge.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@600;700&family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@400;700&display=swap" rel="stylesheet" />
      </head>
      <body className="font-sans">
        <Nav />
        <main className="mx-auto max-w-5xl px-5 py-8">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
