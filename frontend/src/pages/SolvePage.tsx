import { useMemo, useState, useRef, useEffect } from "react";
import { InputPanel } from "../components/input/InputPanel";
import { QuestionReview } from "../components/review/QuestionReview";
import { ResultPanel } from "../components/result/ResultPanel";
import { useExtractQuestion } from "../services/api/useExtractQuestion";
import { useSolveQuestion } from "../services/api/useSolveQuestion";
import { normalizeQuestionText } from "../utils/normalizeQuestionText";
import type { ExtractedQuestionState, InputMode } from "../types/solver";

type SolvePageProps = {
  mode: InputMode;
};

export function SolvePage({ mode }: SolvePageProps) {
  const [questionState, setQuestionState] = useState<ExtractedQuestionState>({
    rawText: "",
    normalizedQuestion: "",
    warnings: [],
  });

  const extractMutation = useExtractQuestion();
  const solveMutation = useSolveQuestion();

  const resultRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (solveMutation.isSuccess) {
      setTimeout(() => {
        resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 100);
    }
  }, [solveMutation.isSuccess]);

  const sourceSummary = useMemo(() => {
    if (mode === "type") {
      return "Manual typing sends text directly to `/solve` after review.";
    }
    if (mode === "upload") {
      return "Image upload will go through `/extract-question`, then the user reviews the detected text.";
    }
    return "Camera scan will capture an image, extract text, then route through the same review + solve flow.";
  }, [mode]);

  const handleInputChange = (value: string) => {
    const normalized = normalizeQuestionText(value);
    setQuestionState({
      rawText: value,
      normalizedQuestion: normalized,
      warnings: [],
    });
  };

  const handleSolve = async () => {
    const question = questionState.normalizedQuestion.trim();
    if (!question) {
      return;
    }
    await solveMutation.mutateAsync({ question });
  };

  const handleExtractFromImage = async (file: File) => {
    const extracted = await extractMutation.mutateAsync(file);
    setQuestionState({
      rawText: extracted.raw_text,
      normalizedQuestion: extracted.normalized_question,
      warnings: extracted.warnings,
    });
  };

  return (
    <main className="workspace-grid">
      <section className="panel stack">
        <div className="panel-header">
          <div>
            <p className="panel-eyebrow">Input</p>
            <h2>Question Capture</h2>
          </div>
          <p className="panel-copy">{sourceSummary}</p>
        </div>
        <InputPanel
          mode={mode}
          value={questionState.rawText}
          onChange={handleInputChange}
          onExtractFromImage={handleExtractFromImage}
          isExtracting={extractMutation.isPending}
          extractError={
            extractMutation.error instanceof Error ? extractMutation.error.message : null
          }
        />
      </section>

      <section className="panel stack">
        <div className="panel-header">
          <div>
            <p className="panel-eyebrow">Review</p>
            <h2>Normalized Question</h2>
          </div>
          <p className="panel-copy">
            Every pipeline should end here before solving. This is the exact payload
            sent to FastAPI.
          </p>
        </div>
        <QuestionReview
          mode={mode}
          questionState={questionState}
          onChange={handleInputChange}
          onSolve={handleSolve}
          isSolving={solveMutation.isPending}
        />
      </section>

      <section className="panel result-panel" ref={resultRef}>
        <div className="panel-header">
          <div>
            <p className="panel-eyebrow">Output</p>
            <h2>Solver Response</h2>
          </div>
          <p className="panel-copy">
            Structured response from `POST /solve`, ready to grow into richer
            category-specific views later.
          </p>
        </div>
        <ResultPanel
          result={solveMutation.data}
          isLoading={solveMutation.isPending}
          error={solveMutation.error instanceof Error ? solveMutation.error.message : null}
        />
      </section>
    </main>
  );
}
