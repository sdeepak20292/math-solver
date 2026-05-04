import type { ExtractQuestionResponse } from "../../types/solver";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || "http://127.0.0.1:8000";

export async function extractQuestionFromImage(file: File): Promise<ExtractQuestionResponse> {
  const formData = new FormData();
  formData.append("image", file);

  const response = await fetch(`${API_BASE_URL}/extract-question`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    let detail = "";
    try {
      const payload = (await response.json()) as { detail?: string };
      detail = payload.detail ?? "";
    } catch {
      detail = await response.text();
    }
    throw new Error(detail || `Extraction failed with status ${response.status}`);
  }

  return response.json() as Promise<ExtractQuestionResponse>;
}
