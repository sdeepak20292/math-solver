import { apiRequest } from "./client";
import type { SolveRequest, SolveResponse } from "../../types/solver";

export function solveQuestion(payload: SolveRequest) {
  return apiRequest<SolveResponse>("/solve", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
