import "./globals.css";

import type { Metadata } from "next";


export const metadata: Metadata = {
  title: "LLM Security Sentinel",
  description: "Full LLM security assessment stack with six attack agents, calibration, and replay."
};


export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="site-nav">
          <div className="site-nav-inner">
            <a href="/" className="brand-mark">LLM Security Sentinel</a>
            <nav className="button-row">
              <a className="button secondary" href="/">New Assessment</a>
              <a className="button secondary" href="/history">History</a>
            </nav>
          </div>
        </header>
        {children}
      </body>
    </html>
  );
}
