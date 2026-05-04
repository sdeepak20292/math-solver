export function normalizeQuestionText(input: string) {
  return input
    .replaceAll("×", "*")
    .replaceAll("÷", "/")
    .replaceAll("π", "pi")
    .replaceAll("−", "-")
    .replace(/\s+/g, " ")
    .trim();
}
