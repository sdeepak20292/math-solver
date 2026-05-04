import { useMemo, useState } from "react";
import { SolvePage } from "./pages/SolvePage";
import type { InputMode } from "./types/solver";

const INPUT_MODES: Array<{ id: InputMode; label: string; description: string }> = [
  {
    id: "type",
    label: "Type",
    description: "Best for the first integration. Users type and solve immediately.",
  },
  {
    id: "upload",
    label: "Upload",
    description: "Upload image flow scaffolded. OCR extraction can plug in here next.",
  },
  {
    id: "scan",
    label: "Scan",
    description: "Camera scan flow scaffolded. Use it once the extraction endpoint is ready.",
  },
];

export function App() {
  const [mode, setMode] = useState<InputMode>("type");

  const activeMode = useMemo(
    () => INPUT_MODES.find((item) => item.id === mode) ?? INPUT_MODES[0],
    [mode]
  );

  return (
    <div className="shell">
      <header className="hero">
        <div>
          <p className="eyebrow">FastAPI + React</p>
          <h1>Math Solver Workspace</h1>
          <p className="hero-copy">
            One review-first flow for typed, uploaded, and scanned questions. Every
            input mode converges into the same backend solve contract.
          </p>
        </div>
        <div className="hero-card">
          <p className="hero-card-label">Active Flow</p>
          <strong>{activeMode.label}</strong>
          <p className="text-muted">{activeMode.description}</p>
        </div>
      </header>

      <section className="mode-switcher">
        {INPUT_MODES.map((item) => (
          <button
            key={item.id}
            type="button"
            className={item.id === mode ? "mode-button active" : "mode-button"}
            onClick={() => setMode(item.id)}
          >
            <span>{item.label}</span>
            <small>{item.description}</small>
          </button>
        ))}
      </section>

      <SolvePage mode={mode} />
    </div>
  );
}
