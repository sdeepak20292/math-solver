import type { SolveResponse } from "../../types/solver";

type ResultPanelProps = {
  result: SolveResponse | undefined;
  isLoading: boolean;
  error: string | null;
};

export function ResultPanel({ result, isLoading, error }: ResultPanelProps) {
  if (isLoading) {
    return (
      <div className="empty-state" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem' }}>
        <div className="loading-spinner"></div>
        <span>Waiting for the solver response...</span>
      </div>
    );
  }

  if (error) {
    return <div className="error-state">{error}</div>;
  }

  if (!result) {
    return (
      <div className="empty-state">
        Solve a question to see category, answer, explanation, and structured steps here.
      </div>
    );
  }

  return (
    <div className="stack">
      <div className="result-summary">
        <div>
          <span className="field-label">Category</span>
          <p>{result.category}</p>
        </div>
        <div>
          <span className="field-label">Answer</span>
          <p className="answer-text">{result.answer}</p>
        </div>
      </div>

      <div className="stack">
        <span className="field-label">Explanation</span>
        <p className="body-copy">{result.explanation}</p>
      </div>

      <div className="stack">
        <span className="field-label">Steps</span>
        <div className="step-list">
          {result.steps.length === 0 ? (
            <p className="body-copy">No structured steps returned.</p>
          ) : (
            result.steps.map((step, index) => (
              <article 
                key={`${step.step}-${step.operation}`} 
                className="step-card"
                style={{
                  opacity: 0,
                  animation: 'fadeIn 0.5s ease-out forwards',
                  animationDelay: `${index * 0.15 + 0.2}s`
                }}
              >
                <div className="step-index">Step {step.step}</div>
                <h3>{step.operation}</h3>
                <pre>{step.expression}</pre>
                <p>{step.explanation}</p>
              </article>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
