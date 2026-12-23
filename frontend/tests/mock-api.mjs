import http from "node:http";

const evidenceSource = {
  source_id: "source-1",
  url: "https://example.org/research",
  title: "Test primary source",
  publisher: "Example Research",
  published_at: "2026-01-15T00:00:00Z",
  age_days: 342,
  platform: "web",
  retrieval_status: "retrieved",
  extraction_method: "html_article",
  content_group_id: "group-1",
  duplicate_of: null,
  assessment_status: "assessed",
  stance: "supports",
  source_role: "primary",
  relevance: "high",
  methodology: "documented",
  rationale: "The source directly addresses the submitted question or claim.",
  evidence_passages: [
    {
      quote: "A directly relevant finding from the source.",
      explanation: "This passage provides evidence relevant to the submitted material."
    }
  ],
  limitations: []
};

const evidence = {
  claim: "A test claim from the submitted material.",
  sources: [evidenceSource],
  relationships: [],
  distinct_content_groups: 1,
  source_independence: "not_established",
  limitations: []
};

function reportFor(payload) {
  const input = String(payload.input || "");
  const isUrl = /^https?:\/\//i.test(input);
  const isText = payload.input_type === "text";
  const isQuestion = !isUrl && !isText && input.trim().endsWith("?");

  if (isUrl && input.includes("private")) {
    return {
      input_kind: "url",
      submitted_input: input,
      status: "insufficient_evidence",
      research_question: null,
      answer: null,
      question_evidence: null,
      submitted_source: {
        url: input,
        final_url: null,
        title: null,
        publisher: null,
        platform: "facebook",
        retrieval_status: "inaccessible",
        extraction_method: null,
        content_sha256: null,
        limitations: ["The post could not be retrieved. Paste its text to continue."]
      },
      claim_results: [],
      limitations: ["The source content was inaccessible; no claim-level verdict was produced."]
    };
  }

  if (isQuestion) {
    return {
      input_kind: "search",
      submitted_input: input,
      status: "completed",
      research_question: input,
      answer: {
        status: "answered",
        answer: "A test answer based on retrieved evidence.",
        source_ids: ["source-1"],
        limitations: []
      },
      question_evidence: evidence,
      submitted_source: null,
      claim_results: [],
      limitations: []
    };
  }

  return {
    input_kind: isUrl ? "url" : "text",
    submitted_input: input,
    status: "completed",
    research_question: null,
    answer: null,
    question_evidence: null,
    submitted_source: isUrl
      ? {
          url: input,
          final_url: input,
          title: "Test social post",
          publisher: "Example",
          platform: "x",
          retrieval_status: "retrieved",
          extraction_method: "html_article",
          content_sha256: "a".repeat(64),
          limitations: []
        }
      : null,
    claim_results: [
      {
        claim: "A test claim from the submitted material.",
        verdict: "mostly_supported",
        summary: "The available evidence supports the main point, with qualifications.",
        explanation: "This test result demonstrates the evidence presentation and verdict layout.",
        supporting_source_ids: ["source-1"],
        contradicting_source_ids: [],
        context_source_ids: [],
        limitations: [],
        evidence
      }
    ],
    limitations: []
  };
}

const server = http.createServer((request, response) => {
  response.setHeader("Access-Control-Allow-Origin", "*");
  response.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  response.setHeader("Access-Control-Allow-Headers", "Content-Type");

  if (request.method === "OPTIONS") {
    response.writeHead(204);
    response.end();
    return;
  }

  if (request.method === "GET" && request.url === "/health") {
    response.writeHead(200, { "Content-Type": "application/json" });
    response.end(JSON.stringify({ status: "ok" }));
    return;
  }

  if (request.method !== "POST" || request.url !== "/api/v1/investigations/run") {
    response.writeHead(404, { "Content-Type": "application/json" });
    response.end(JSON.stringify({ detail: "Not found" }));
    return;
  }

  let body = "";
  request.on("data", (chunk) => {
    body += chunk;
    if (body.length > 25_000) {
      response.writeHead(413, { "Content-Type": "application/json" });
      response.end(JSON.stringify({ detail: "Test request too large" }));
      request.destroy();
    }
  });

  request.on("end", () => {
    try {
      const payload = JSON.parse(body);
      response.writeHead(200, { "Content-Type": "application/json" });
      response.end(JSON.stringify(reportFor(payload)));
    } catch {
      response.writeHead(400, { "Content-Type": "application/json" });
      response.end(JSON.stringify({ detail: "Invalid JSON" }));
    }
  });
});

server.listen(8000);
