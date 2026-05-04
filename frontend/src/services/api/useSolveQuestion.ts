import { useMutation } from "@tanstack/react-query";
import { solveQuestion } from "./solver";

export function useSolveQuestion() {
  return useMutation({
    mutationFn: solveQuestion,
  });
}
