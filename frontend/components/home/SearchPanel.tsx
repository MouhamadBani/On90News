"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { fadeInUp, staggerChildren } from "@/lib/motion";

type SearchPanelProps = {
  delay?: number;
};

const QUICK_SUGGESTIONS: string[] = [
  "latest credible bad news about Tesla",
  "official reports on Nvidia export controls",
  "Apple supply chain issues this month"
];

export default function SearchPanel({ delay = 0 }: SearchPanelProps) {
  const router = useRouter();
  const [query, setQuery] = useState<string>("");
  const [company, setCompany] = useState<string>("");

  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmedQuery = query.trim();
    if (!trimmedQuery) {
      return;
    }

    const params = new URLSearchParams();
    params.set("q", trimmedQuery);
    if (company.trim()) {
      params.set("company", company.trim());
    }

    router.push(`/results?${params.toString()}`);
  };

  return (
    <motion.section className="search-zone" variants={fadeInUp(delay)} initial="hidden" animate="show">
      <div className="search-card">
        <form onSubmit={onSubmit}>
          <div className="grid gap-4 sm:grid-cols-[1fr_1fr_auto]">
            <div>
              <label htmlFor="query" className="ui-label">
                Search
              </label>
              <div className="field-shell">
                <Input
                  id="query"
                  aria-label="Search query"
                  placeholder="official reports on Nvidia export controls"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  required
                />
              </div>
            </div>

            <div>
              <label htmlFor="company" className="ui-label">
                Company Filter
              </label>
              <div className="field-shell">
                <Input
                  id="company"
                  aria-label="Company filter"
                  placeholder="Tesla, Apple, Nvidia"
                  value={company}
                  onChange={(event) => setCompany(event.target.value)}
                />
              </div>
            </div>

            <div className="sm:self-end">
              <motion.div whileHover={{ y: -2 }} whileTap={{ y: 0 }}>
                <Button type="submit" className="scan-button w-full sm:w-auto">
                  Analyze
                </Button>
              </motion.div>
            </div>
          </div>
        </form>

        <motion.div className="suggestion-row" variants={staggerChildren(0.05, 0.04)} initial="hidden" animate="show">
          {QUICK_SUGGESTIONS.map((suggestion) => (
            <motion.button
              key={suggestion}
              type="button"
              variants={fadeInUp(0)}
              className="suggestion-chip"
              onClick={() => setQuery(suggestion)}
            >
              {suggestion}
            </motion.button>
          ))}
        </motion.div>
      </div>
    </motion.section>
  );
}

