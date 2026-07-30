"use client";

import { usePathname } from "next/navigation";


export function SiteNav() {
  const pathname = usePathname();
  const isMarketing = pathname === "/";

  return (
    <header className={`site-nav ${isMarketing ? "" : "app-mode"}`}>
      <div className="site-nav-inner">
        <a href="/" className="brand-mark">SENTINEL</a>

        {isMarketing ? (
          <>
            <nav className="nav-links">
              <a className="nav-link" href="#how-it-works">How it works</a>
              <a className="nav-link" href="#coverage">Coverage</a>
              <a className="nav-link" href="/history">History</a>
            </nav>
            <a className="nav-cta" href="/new">Start Assessment</a>
          </>
        ) : (
          <nav className="button-row">
            <a className="button secondary" href="/new">New Assessment</a>
            <a className="button secondary" href="/history">History</a>
          </nav>
        )}
      </div>
    </header>
  );
}
