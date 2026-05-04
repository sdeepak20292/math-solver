import type { ExtractedQuestionState, InputMode } from "../../types/solver";

type QuestionReviewProps = {
  mode: InputMode;
  questionState: ExtractedQuestionState;
  onChange: (value: string) => void;
  onSolve: () => void;
  isSolving: boolean;
};

export function QuestionReview({
  mode,
  questionState,
  onChange,
  onSolve,
  isSolving,
}: QuestionReviewProps) {
  const solveDisabled = !questionState.normalizedQuestion.trim() || isSolving;

  return (
    <div className="stack">
      <div className="review-callout">
        <strong>Pipeline contract</strong>
        <p>
          {mode === "type"
            ? "Typed text is lightly normalized here before it reaches the backend."
            : "Extracted image text should always be editable here before solving."}
        </p>
      </div>

      <label className="stack">
        <span className="field-label">Question sent to FastAPI</span>
        <textarea
          className="text-area review-area"
          rows={8}
          value={questionState.normalizedQuestion}
          onChange={(event) => onChange(event.target.value)}
          placeholder="Normalized question"
        />
      </label>

      {questionState.warnings.length > 0 ? (
        <div className="warning-box">
          <span className="field-label">Review notes</span>
          <ul className="warning-list">
            {questionState.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      ) : null}

      <div className="request-preview">
        <span className="field-label">Request preview</span>
        <pre>{JSON.stringify({ question: questionState.normalizedQuestion }, null, 2)}</pre>
      </div>

      <div className="action-row">
        <button type="button" className="primary-button" onClick={onSolve} disabled={solveDisabled}>
          {isSolving ? "Solving..." : "Solve Question"}
        </button>
      </div>
    </div>
  );
}
