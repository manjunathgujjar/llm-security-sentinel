import "./globals.css";

import type { Metadata } from "next";
import { IBM_Plex_Mono, Sora } from "next/font/google";

import { SiteNav } from "@/components/SiteNav";

const sora = Sora({
  subsets: ["latin"],
  variable: "--font-sora",
  weight: ["300", "400", "500", "600", "700"],
});

const monoFont = IBM_Plex_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  weight: ["400", "500", "600"],
});


export const metadata: Metadata = {
  title: "Sentinel AI",
  description: "Autonomous AI red-teaming: six attack agents, human approval, replayable findings."
};


export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${sora.variable} ${monoFont.variable}`}>
      <body className="font-sora antialiased">
        <SiteNav />
        {children}
      </body>
    </html>
  );
}
