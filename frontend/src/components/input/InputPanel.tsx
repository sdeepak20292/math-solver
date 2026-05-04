import type { ChangeEvent } from "react";
import type { InputMode } from "../../types/solver";

type InputPanelProps = {
  mode: InputMode;
  value: string;
  onChange: (value: string) => void;
  onExtractFromImage: (file: File) => void;
  isExtracting: boolean;
  extractError: string | null;
};

export function InputPanel({
  mode,
  value,
  onChange,
  onExtractFromImage,
  isExtracting,
  extractError,
}: InputPanelProps) {
  if (mode === "type") {
    return (
      <label className="stack">
        <span className="field-label">Type your question</span>
        <textarea
          className="text-area"
          rows={8}
          placeholder="Example: differentiate log(x^2 + 1)"
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
      </label>
    );
  }

  const handleFileUpload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    onExtractFromImage(file);
  };

  return (
    <div className="stack">
      <div className="dropzone">
        <p className="dropzone-title">{mode === "upload" ? "Upload question image" : "Camera scan placeholder"}</p>
        <p className="dropzone-copy">
          Upload mode now sends the selected image to `/extract-question`, then fills
          the shared review box with extracted text.
        </p>
        {mode === "upload" ? (
          <input type="file" accept="image/*" onChange={handleFileUpload} />
        ) : (
          <button type="button" className="secondary-button" onClick={() => onChange("Camera capture preview will appear here once connected to OCR.")}>
            Simulate scan capture
          </button>
        )}
        {isExtracting ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '1rem' }}>
            <div className="loading-spinner" style={{ width: '16px', height: '16px', borderWidth: '2px' }}></div>
            <p className="text-muted" style={{ margin: 0 }}>Extracting text from image...</p>
          </div>
        ) : null}
        {extractError ? <p className="error-inline">{extractError}</p> : null}
      </div>
      <label className="stack">
        <span className="field-label">Temporary extracted text</span>
        <textarea
          className="text-area"
          rows={6}
          placeholder="OCR output lands here before review."
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
      </label>
    </div>
  );
}
