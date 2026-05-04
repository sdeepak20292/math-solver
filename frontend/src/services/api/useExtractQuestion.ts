import { useMutation } from "@tanstack/react-query";
import { extractQuestionFromImage } from "./extract";

export function useExtractQuestion() {
  return useMutation({
    mutationFn: extractQuestionFromImage,
  });
}
