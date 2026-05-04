export type InputMode = "type" | "upload" | "scan";

export type SolveStep = {
  step: number;
  operation: string;
  expression: string;
  explanation: string;
};

export type SolveRequest = {
  question: string;
};

export type SolveResponse = {
  category: string;
  answer: string;
  explanation: string;
  steps: SolveStep[];
};

export type ExtractedQuestionState = {
  rawText: string;
  normalizedQuestion: string;
  warnings: string[];
};

export type ExtractQuestionResponse = {
  raw_text: string;
  normalized_question: string;
  warnings: string[];
};
