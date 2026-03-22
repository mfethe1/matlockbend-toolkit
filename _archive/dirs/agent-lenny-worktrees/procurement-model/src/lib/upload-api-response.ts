export type UploadApiError = {
  error?: string;
  message?: string;
  code?: string;
  status?: number;
  correlationId?: string;
  failedFiles?: Array<{ fileName: string; reason: string }>;
  estimateId?: string;
};

function getResponseCorrelationId(response: Response): string | undefined {
  return response.headers.get("x-correlation-id") || undefined;
}

function buildNonJsonResponseError(response: Response): UploadApiError {
  const isTimeout = response.status === 524;

  return {
    code: "UPLOAD_NON_JSON_RESPONSE",
    status: response.status,
    correlationId: getResponseCorrelationId(response),
    message: isTimeout
      ? "Upload timed out. Try a smaller file or check your connection."
      : "Upload service temporarily unavailable. Please try again.",
  };
}

export async function readUploadApiResponseSafe(response: Response): Promise<UploadApiError | null> {
  const contentType = response.headers.get("content-type")?.toLowerCase() || "";
  const isJson = contentType.includes("application/json");

  if (!isJson) {
    return buildNonJsonResponseError(response);
  }

  const text = await response.text();
  if (!text) {
    return buildNonJsonResponseError(response);
  }

  try {
    const parsed = JSON.parse(text) as UploadApiError;
    return {
      ...parsed,
      status: parsed.status ?? response.status,
      correlationId: parsed.correlationId ?? getResponseCorrelationId(response),
    };
  } catch {
    return buildNonJsonResponseError(response);
  }
}

export function toActionableUploadError(payload: UploadApiError | null | undefined, statusFallback?: number): string {
  const base = payload?.error || payload?.message || "Upload failed. Please retry.";
  const details = payload?.failedFiles?.length
    ? `\n${payload.failedFiles.map((f) => `• ${f.fileName}: ${f.reason}`).join("\n")}`
    : "";

  const retryHint = payload?.code === "UPLOAD_FORMDATA_PARSE_FAILED"
    ? "\nTip: Mobile Safari can fail multipart uploads on weak networks. Retry once; if it repeats, switch to Wi-Fi."
    : "\nPlease retry. If this keeps happening, contact support and share the reference code.";

  const code = payload?.code ? `\nCode: ${payload.code}` : "";
  const reference = payload?.correlationId
    ? payload.correlationId
    : `HTTP ${statusFallback ?? payload?.status ?? "unknown"}`;

  return `${base}${details}${retryHint}${code}\nReference: ${reference}`;
}
