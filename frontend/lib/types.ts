export type InputKind = "search" | "url" | "text";
export type Verdict =
  | "supported"
  | "mostly_supported"
  | "misleading"
  | "unsupported"
  | "contradicted"
  | "insufficient_evidence"
  | "outdated";

export interface EvidencePassage {
  quote: string;
  explanation: string;
}

export interface EvidenceSource {
  source_id: string;
  url: string;
  title: string;
  publisher: string | null;
  published_at: string | null;
  age_days: number | null;
  platform: string;
  retrieval_status: "retrieved" | "inaccessible";
  extraction_method: string | null;
  content_group_id: string;
  duplicate_of: string | null;
  assessment_status: string;
  stance: "supports" | "contradicts" | "context" | "unrelated" | null;
  source_role: "primary" | "secondary" | "opinion" | "unknown" | null;
  relevance: "high" | "medium" | "low" | "none" | null;
  methodology: "documented" | "not_applicable" | "unclear" | null;
  rationale: string | null;
  evidence_passages: EvidencePassage[];
  limitations: string[];
}

export interface EvidenceReport {
  claim: string;
  sources: EvidenceSource[];
  relationships: Array<{
    source_ids: [string, string];
    relationship: "exact_duplicate" | "near_duplicate" | "same_canonical_url";
    content_similarity: number | null;
    basis: string;
  }>;
  distinct_content_groups: number;
  source_independence: "not_established";
  limitations: string[];
}

export interface ClaimVerdictResult {
  claim: string;
  verdict: Verdict;
  summary: string;
  explanation: string;
  supporting_source_ids: string[];
  contradicting_source_ids: string[];
  context_source_ids: string[];
  limitations: string[];
  evidence: EvidenceReport;
}

export interface QuestionAnswerResult {
  status: "answered" | "insufficient_evidence";
  answer: string;
  source_ids: string[];
  limitations: string[];
}

export interface SubmittedSourceSummary {
  url: string;
  final_url: string | null;
  title: string | null;
  publisher: string | null;
  platform: string;
  retrieval_status: "retrieved" | "inaccessible";
  extraction_method: string | null;
  content_sha256: string | null;
  limitations: string[];
}

export interface InvestigationReport {
  input_kind: InputKind;
  submitted_input: string;
  status: "completed" | "partial" | "insufficient_evidence";
  research_question: string | null;
  answer: QuestionAnswerResult | null;
  question_evidence: EvidenceReport | null;
  submitted_source: SubmittedSourceSummary | null;
  claim_results: ClaimVerdictResult[];
  limitations: string[];
}
