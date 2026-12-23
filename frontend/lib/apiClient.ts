import type { InvestigationReport, InputKind } from "./types";

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_QUNDAR_API_URL || "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

export async function runInvestigation(
  input: string,
  inputType: "auto" | InputKind,
  signal: AbortSignal
): Promise<InvestigationReport> {
  const response = await fetch(`${API_BASE_URL}/investigations/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ input, input_type: inputType }),
    signal,
    cache: "no-store"
  });

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const record = payload && typeof payload === "object"
      ? payload as Record<string, unknown>
      : {};
    const detail = typeof record.detail === "string" ? record.detail : null;
    const error = record.error && typeof record.error === "object"
      ? (record.error as Record<string, unknown>).message
      : null;
    throw new Error(
      detail || (typeof error === "string" ? error : null) ||
      `Qundar could not complete the request (HTTP ${response.status}).`
    );
  }
  if (!payload || typeof payload !== "object") {
    throw new Error("Qundar returned an unreadable response. Please try again.");
  }
  return payload as InvestigationReport;
}
