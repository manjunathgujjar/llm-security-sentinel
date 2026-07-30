"use client";

import { lazy, Suspense, useEffect, useRef } from "react";

const Spline = lazy(() => import("@splinetool/react-spline"));


export function Hero() {
  const splineWrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const node = splineWrapRef.current;
    if (!node) return;

    // Spline's own scene binds wheel events to its camera (zoom/orbit), which
    // fights with normal page scrolling. Intercept wheel events in the capture
    // phase so they never reach the canvas, while leaving mousemove/hover alone
    // so cursor-tracking effects inside the scene keep working.
    const blockWheel = (event: WheelEvent) => {
      event.stopPropagation();
    };

    node.addEventListener("wheel", blockWheel, { capture: true, passive: true });
    return () => node.removeEventListener("wheel", blockWheel, { capture: true });
  }, []);

  return (
    <section className="hero-section">
      <div className="hero-spline-wrap" ref={splineWrapRef}>
        <Suspense fallback={<div className="hero-spline-fallback" />}>
          <Spline scene="https://prod.spline.design/Slk6b8kz3LRlKiyk/scene.splinecode" style={{ width: "100%", height: "100%" }} />
        </Suspense>
      </div>

      <div className="hero-overlay" />

      <div className="hero-content">
        <h1 className="hero-heading animate-fade-up" style={{ animationDelay: "0.2s" }}>
          SENTINEL<span className="accent"> AI</span>
        </h1>

        <p className="hero-sub animate-fade-up" style={{ animationDelay: "0.4s" }}>
          We red-team your AI before attackers do.
        </p>

        <p className="hero-desc animate-fade-up" style={{ animationDelay: "0.55s" }}>
          Six autonomous attack agents probe your chatbot or agent for OWASP LLM Top 10 vulnerabilities.
          Human-approved before anything runs, every finding replayable, deployed in minutes — not weeks.
        </p>

        <div className="hero-ctas animate-fade-up" style={{ animationDelay: "0.7s" }}>
          <a href="/new" className="hero-btn primary">Start an Assessment</a>
          <a href="#how-it-works" className="hero-btn white">See How It Works</a>
        </div>

        <p className="hero-trust animate-fade-up" style={{ animationDelay: "0.85s" }}>
          OWASP LLM Top 10 aligned. Human approval on every run. Every finding replayable.
        </p>
      </div>
    </section>
  );
}
