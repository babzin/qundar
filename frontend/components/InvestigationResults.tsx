import type { InvestigationReport } from "@/lib/types";
import { SourceTrail } from "./ui/SourceTrail";
import { VerdictCard } from "./ui/VerdictCard";

const STATUS: Record<InvestigationReport["status"], string> = {
  completed: "Investigation completed",
  partial: "Partially completed",
  insufficient_evidence: "Insufficient evidence"
};

export function InvestigationResults({ report }: { report: InvestigationReport }) {
  return (
    <section className="results-region" aria-label="Investigation results">
      <div className="results-heading">
        <div><p className="eyebrow">Qundar report</p><h2>{STATUS[report.status]}</h2></div>
        <span className="neutral-tag">{report.input_kind}</span>
      </div>

      {report.submitted_source && (
        <section className="submitted-source">
          <h3>Submitted link</h3>
          <a href={report.submitted_source.final_url || report.submitted_source.url} target="_blank" rel="noopener noreferrer nofollow">
            {report.submitted_source.title || report.submitted_source.url}
          </a>
          <p className="source-meta">
            {report.submitted_source.publisher || report.submitted_source.platform}
            {" · "}
            {report.submitted_source.retrieval_status === "retrieved" ? "Content retrieved" : "Content inaccessible"}
          </p>
          {report.submitted_source.extraction_method === "metadata_only" && (
            <p className="source-notice">Only page metadata was available. This is not a full inspection of the post or article.</p>
          )}
          {report.submitted_source.limitations.length > 0 && (
            <p className="source-notice">{report.submitted_source.limitations.join(" ")}</p>
          )}
        </section>
      )}

      {report.answer && (
        <section className="answer-result">
          <div className="section-heading">
            <h2>Answer</h2>
            <span className="neutral-tag">{report.answer.status === "answered" ? "Evidence-backed" : "Not established"}</span>
          </div>
          <p className="answer-copy">{report.answer.answer}</p>
          {report.question_evidence && (
            <SourceTrail sources={report.question_evidence.sources} selectedSourceIds={report.answer.source_ids} />
          )}
          {report.answer.limitations.length > 0 && (
            <details className="report-limitations">
              <summary>Answer limitations</summary>
              <ul>{report.answer.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul>
            </details>
          )}
        </section>
      )}

      {report.claim_results.length > 0 && (
        <div className="claim-results-list">
          {report.claim_results.map((result, index) => (
            <VerdictCard key={`${index}-${result.claim}`} result={result} index={index} />
          ))}
        </div>
      )}

      {report.claim_results.length === 0 && !report.answer && (
        <p className="empty-result">No checkable claims could be assessed from this submission.</p>
      )}

      {report.limitations.length > 0 && (
        <details className="report-limitations overall-limitations">
          <summary>Investigation limitations</summary>
          <ul>{report.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul>
        </details>
      )}
    </section>
  );
}
