"use client";

import { FormEvent, useState } from "react";
import { runInvestigation } from "@/lib/apiClient";
import type { InvestigationReport } from "@/lib/types";
import { InvestigationResults } from "@/components/InvestigationResults";

type InputMode = "auto" | "text";

export function SearchBar() {
  const [value, setValue] = useState("");
  const [mode, setMode] = useState<InputMode>("auto");
  const [report, setReport] = useState<InvestigationReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = value.trim();
    if (!input || loading) return;

    setLoading(true);
    setError(null);
    setReport(null);

    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 185000);
    try {
      const result = await runInvestigation(input, mode, controller.signal);
      setReport(result);
    } catch (caught) {
      if (caught instanceof Error && caught.name === "AbortError") {
        setError("This investigation took too long. Try a shorter question or link.");
      } else {
        setError(
          caught instanceof Error
            ? caught.message
            : "Qundar could not complete this investigation. Please try again."
        );
      }
    } finally {
      window.clearTimeout(timeout);
      setLoading(false);
    }
  }

  return (
    <div className="workspace">
      <section className="search-intro">
        <h1>Search or paste a link</h1>
        <p>
          Enter a question or claim, or paste a public link. Qundar will inspect
          accessible sources and explain what the evidence supports.
        </p>
      </section>

      <form className="investigation-form" onSubmit={submit}>
        <label className="visually-hidden" htmlFor="investigation-input">
          Question, claim or link
        </label>
        <textarea
          id="investigation-input"
          className="investigation-input"
          value={value}
          onChange={(event) => setValue(event.target.value)}
          placeholder={
            mode === "auto"
              ? "Ask a question, enter a claim, or paste a link..."
              : "Paste the text you want Qundar to investigate..."
          }
          maxLength={20000}
          rows={3}
          required
          disabled={loading}
        />
        <div className="form-actions">
          <button
            className="mode-toggle"
            type="button"
            onClick={() => setMode((current) => current === "auto" ? "text" : "auto")}
            disabled={loading}
          >
            {mode === "auto" ? "Paste text instead" : "Use search or link"}
          </button>
          <div className="submit-group">
            <span className="character-count">{value.length.toLocaleString()} / 20,000</span>
            <button className="primary-button" type="submit" disabled={!value.trim() || loading}>
              {loading ? "Investigating…" : "Investigate"}
            </button>
          </div>
        </div>
      </form>

      <p className="input-guidance">
        Questions and claims are searched. Links are inspected only where their content is accessible.
      </p>

      {loading && (
        <p className="loading-message" role="status" aria-live="polite">
          Investigating the claim and reviewing available evidence. This can take a little while.
        </p>
      )}
      {error && <div className="error-message" role="alert">{error}</div>}
      {report && <InvestigationResults report={report} />}
    </div>
  );
}
