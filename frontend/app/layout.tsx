import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "One90News",
  description: "Structured company intelligence and explainable credibility scoring for decision-support workflows.",
  icons: {
    icon: [
      { url: "/icon.svg", type: "image/svg+xml" },
      { url: "/branding/one90news-logo.svg", type: "image/svg+xml" }
    ],
    shortcut: "/favicon.svg",
    apple: "/favicon.svg"
  }
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-bgPage text-accentDeep">{children}</body>
    </html>
  );
}
