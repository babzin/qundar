import type { EvidenceSource } from "@/lib/types";

interface SourceTrailProps {
  sources: EvidenceSource[];
  selectedSourceIds?: string[];
  selectedLabel?: string;
}

function label(value: string | null | undefined): string {
  return value ? value.replaceAll("_", " ") : "Not assessed";
}

function published(value: string | null): string {
  if (!value) return "Publication date unavailable";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime())
    ? value
    : `Published ${parsed.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })}`;
}

export function SourceTrail({ sources, selectedSourceIds = [], selectedLabel = "Cited in answer" }: SourceTrailProps) {
  if (!sources.length) {
    return <section className="source-trail"><h3>Evidence and sources</h3><p className="muted-copy">No sources were available to inspect.</p></section>;
  }

  const selected = new Set(selectedSourceIds);
  return (
    <section className="source-trail" aria-label="Evidence and sources">
      <div className="section-heading">
        <h3>Evidence and sources</h3>
        <span className="subtle-count">{sources.length} source{sources.length === 1 ? "" : "s"}</span>
      </div>
      <div className="source-list">
        {sources.map((source) => {
          const status = source.assessment_status === "duplicate"
            ? "Repeated content"
            : source.retrieval_status === "inaccessible"
              ? "Could not inspect"
              : label(source.stance || source.assessment_status);
          return (
            <article className="source-card" key={source.source_id}>
              <div className="source-card-heading">
                <div className="source-title-wrap">
                  <a className="source-title" href={source.url} target="_blank" rel="noopener noreferrer nofollow">
                    {source.title || source.url}
                  </a>
                  <p className="source-meta">{source.publisher || source.platform} · {published(source.published_at)}</p>
                </div>
                <span className="neutral-tag">{selected.has(source.source_id) ? selectedLabel : status}</span>
              </div>

              {source.retrieval_status === "inaccessible" && (
                <p className="source-notice">Qundar could not inspect the full content at this link.</p>
              )}
              {source.extraction_method === "metadata_only" && (
                <p className="source-notice">This assessment uses page metadata only, not the full article or post.</p>
              )}
              {source.assessment_status === "duplicate" && (
                <p className="source-notice">This repeats content already represented by another source and is not counted as additional confirmation.</p>
              )}
              {source.rationale && <p className="source-rationale">{source.rationale}</p>}

              {source.evidence_passages.length > 0 && (
                <div className="evidence-passages">
                  {source.evidence_passages.map((passage, index) => (
                    <blockquote key={`${source.source_id}-${index}`}>
                      <p>“{passage.quote}”</p>
                      <footer>{passage.explanation}</footer>
                    </blockquote>
                  ))}
                </div>
              )}

              {(source.source_role || source.relevance || source.methodology) && (
                <p className="source-assessment-meta">
                  {source.source_role && <>Source role: {label(source.source_role)} (model assessed)</>}
                  {source.relevance && <> · Relevance: {label(source.relevance)}</>}
                  {source.methodology && <> · Method: {label(source.methodology)}</>}
                </p>
              )}

              {source.limitations.length > 0 && (
                <details className="source-limitations">
                  <summary>Source limitations</summary>
                  <ul>{source.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul>
                </details>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
