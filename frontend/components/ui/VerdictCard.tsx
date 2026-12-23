import type { ClaimVerdictResult } from "@/lib/types";
import { SourceTrail } from "./SourceTrail";

const LABELS: Record<ClaimVerdictResult["verdict"], string> = {
  supported: "Supported",
  mostly_supported: "Mostly supported",
  misleading: "Misleading",
  unsupported: "Unsupported",
  contradicted: "Contradicted",
  insufficient_evidence: "Insufficient evidence",
  outdated: "Outdated"
};

export function VerdictCard({ result, index }: { result: ClaimVerdictResult; index: number }) {
  const cited = [
    ...result.supporting_source_ids,
    ...result.contradicting_source_ids,
    ...result.context_source_ids
  ];

  return (
    <article className="claim-result">
      <div className="claim-result-heading">
        <div>
          <p className="eyebrow">Claim {index + 1}</p>
          <h2>{result.claim}</h2>
        </div>
        <span className="verdict-label">{LABELS[result.verdict]}</span>
      </div>
      <p className="result-summary">{result.summary}</p>
      <p className="result-explanation">{result.explanation}</p>
      <div className="evidence-counts">
        <span>{result.supporting_source_ids.length} supporting</span>
        <span>{result.contradicting_source_ids.length} contradicting</span>
        <span>{result.context_source_ids.length} contextual</span>
      </div>
      <SourceTrail sources={result.evidence.sources} selectedSourceIds={cited} selectedLabel="Cited in verdict" />
      <p className="independence-note">
        Source independence has not been established. Repeated content is grouped so it is not mistaken for additional confirmation.
      </p>
      {result.limitations.length > 0 && (
        <details className="report-limitations">
          <summary>What limits this conclusion?</summary>
          <ul>{result.limitations.map((item, itemIndex) => <li key={itemIndex}>{item}</li>)}</ul>
        </details>
      )}
    </article>
  );
}
