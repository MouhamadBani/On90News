"use client";

import { motion } from "framer-motion";
import { fadeInUp, staggerChildren } from "@/lib/motion";

type StatusBarProps = {
  delay?: number;
};

export default function StatusBar({ delay = 0 }: StatusBarProps) {
  return (
    <motion.section
      className="status-shell"
      role="status"
      aria-live="polite"
      variants={fadeInUp(delay)}
      initial="hidden"
      animate="show"
    >
      <motion.div className="layout-grid status-inner" variants={staggerChildren(0.06, 0.04)}>
        <motion.div className="status-item" variants={fadeInUp(0)}>
          <span className="status-dot status-dot-live live-dot" aria-hidden="true" />
          Live Ingestion
        </motion.div>
        <motion.div className="status-item" variants={fadeInUp(0)}>
          <span className="status-dot" aria-hidden="true" />
          Indexed Articles
        </motion.div>
        <motion.div className="status-item" variants={fadeInUp(0)}>
          <span className="status-dot" aria-hidden="true" />
          Credibility Scoring
        </motion.div>
      </motion.div>
    </motion.section>
  );
}
