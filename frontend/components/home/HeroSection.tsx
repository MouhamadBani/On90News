"use client";

import { motion } from "framer-motion";

import Logo from "@/components/ui/Logo";
import { fadeInUp } from "@/lib/motion";

type HeroSectionProps = {
  delay?: number;
};

export default function HeroSection({ delay = 0 }: HeroSectionProps) {
  return (
    <motion.section
      className="hero-section precision-corners"
      variants={fadeInUp(delay)}
      initial="hidden"
      animate="show"
    >
      <div className="hero-content">
        <Logo className="mb-8" />
        <div className="eyebrow-tag">Analyst Intelligence Platform</div>

        <h1 className="hero-title">
          <span className="text-[var(--accent-deep)]">ONE</span>
          <span className="hero-title-accent">90</span>
          <span className="text-[var(--accent-deep)]">NEWS</span>
          <span className="text-[var(--accent-deep)]"> makes company signals clear and credible.</span>
        </h1>

        <div className="hero-underline" />

        <p className="hero-subtitle">Search quickly, verify evidence, and act with confidence.</p>
        <p className="hero-body">
          Built for serious intelligence work: source-aware retrieval, event clustering, and explainable confidence
          scoring in one clean workflow.
        </p>
      </div>
    </motion.section>
  );
}

