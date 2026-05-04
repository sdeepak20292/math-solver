# Math Solver Workspace

A full-stack AI-powered math solver built with **FastAPI**, **React**, **SymPy**, **Tesseract OCR**, and **open-source LLMs**.

The application supports:

- typing a question manually
- uploading an image and extracting the question
- a shared review-first flow before solving
- deterministic solving for multiple math categories
- structured explanations and step-by-step output

## Overview

This project is designed as a modular math-solving workspace where every input mode converges into the same backend solve contract.

At a high level:

- the **frontend** captures the question through typing, upload, or scan-oriented flows
- the **backend** normalizes the question, classifies the category, and routes it to the appropriate solver
- deterministic solvers handle categories such as algebra, trigonometry, calculus, and sets
- **open-source LLMs** are used for classification, fallback reasoning, and natural-language explanation generation

## Tech Stack

### Frontend

- React 18
- TypeScript
- Vite
- TanStack Query

### Backend

- FastAPI
- Pydantic
- SymPy
- Pillow
- pytesseract
- python-dotenv

### AI / Math

- SymPy for deterministic symbolic solving
- Tesseract OCR for image-based question extraction
- open-source LLMs for:
  - question classification
  - fallback solving
  - explanation generation

## Key Features

- Unified solve flow for typed, uploaded, and scanned questions
- Review-first UI so extracted text can be corrected before solving
- Deterministic symbolic solvers for:
  - Algebra
  - Trigonometry
  - Calculus
    - Differentiation
    - Integration
  - Sets
- OCR-based extraction for image uploads
- Structured API response with:
  - `category`
  - `answer`
  - `explanation`
  - `steps`

## Project Structure

```text
math_solver/
  backend/
    app/
      core/
      routes/
      services/
        explain/
        llm_client/
        ocr/
        preprocess/
        router/
        solve/
      main.py
    requirements.txt
  frontend/
    src/
      components/
      pages/
      services/
      types/
      utils/
    package.json
```

## Application Flow

The application is built around a single shared question pipeline.

### 1. Type Flow

1. User types a question in the frontend.
2. Frontend performs light normalization.
3. The normalized question is shown in the review panel.
4. Frontend sends:

```json
{
  "question": "Solve (2cos^2x - 1 = 0)"
}
```

to `POST /solve`.

5. Backend classifies the problem and routes it to a deterministic solver or fallback model.
6. Backend returns a structured response.

### 2. Upload Flow

1. User uploads an image.
2. Frontend sends the image to `POST /extract-question`.
3. Backend performs OCR and normalization.
4. Frontend fills the review panel with extracted text.
5. User edits if needed.
6. Frontend sends the final reviewed question to `POST /solve`.

### 3. Scan Flow

The scan flow follows the same architecture as upload:

- capture image
- extract question
- review normalized text
- solve through the same backend contract

## Backend Solving Pipeline

The main backend orchestration happens through a routing layer that:

1. classifies the question category
2. selects a matching solver
3. generates explanation and steps
4. returns a structured JSON response

### Supported Categories

- **Arithmetic**
  - simple direct evaluation
- **Algebra**
  - symbolic equation solving using SymPy
- **Trigonometry**
  - parser + deterministic trig solving
- **Calculus**
  - deterministic differentiation solver
  - deterministic integration solver
- **Sets**
  - deterministic finite-set and basic set-operation solver
- **Word Problems / Fallback**
  - handled through open-source LLM-based reasoning

## API Endpoints

### `POST /solve`

Accepts a normalized math question:

```json
{
  "question": "2x + 4 = 4"
}
```

Example response:

```json
{
  "category": "Algebra",
  "answer": "x = 0",
  "explanation": "To solve the equation 2x + 4 = 4, we isolate the variable x.",
  "steps": [
    {
      "step": 1,
      "operation": "Subtract 4 from both sides",
      "expression": "2x = 0",
      "explanation": "This removes the constant term from the left side."
    },
    {
      "step": 2,
      "operation": "Divide both sides by 2",
      "expression": "x = 0",
      "explanation": "This isolates x."
    }
  ]
}
```

### `POST /extract-question`

Accepts an image upload as `multipart/form-data`:

- field name: `image`

Example response:

```json
{
  "raw_text": "Solve 2x + 4 = 4",
  "normalized_question": "2*x + 4 = 4",
  "warnings": [
    "The extracted text was normalized before review."
  ]
}
```

## Frontend Experience

The frontend is intentionally designed as a **review-first workspace**:

- users choose an input mode
- the question is captured or extracted
- the normalized text is reviewed before solving
- the result is shown in a structured response panel

The current interface includes:

- mode switching between **Type**, **Upload**, and **Scan**
- input capture panel
- normalized review panel
- structured solver response panel

## Example UI Walkthrough

For a question such as:

```text
Solve (2cos^2x - 1 = 0)
```

the UI flow is:

1. user types the question in the **Type** flow
2. the question appears in the review section
3. the frontend sends the reviewed text to `/solve`
4. the backend classifies it as **Algebra** or **Trigonometry** depending on normalization/routing logic
5. the solver returns:
   - category
   - final answer
   - explanation
   - structured steps

The screenshots used during development show:

- the landing workspace with input-mode switching
- manual question entry in the input panel
- a structured solver response section with category, answer, explanation, and steps

If you want to embed screenshots directly in this README later, add them under a folder like `docs/images/` and reference them here.

## OCR Notes

The current upload flow uses **Tesseract OCR** through `pytesseract`.

Important:

- Tesseract must be installed on the machine
- if needed, set `TESSERACT_CMD` in `backend/.env`

Example:

```env
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

## Local Setup

## Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend runs by default on:

```text
http://127.0.0.1:8000
```

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Frontend runs by default on:

```text
http://127.0.0.1:5173
```

## Environment Variables

### Backend

Typical backend `.env` values:

```env
HF_TOKEN=your_huggingface_token
HF_API_URL=https://router.huggingface.co/v1
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

### Frontend

Typical frontend `.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Design Principles

- Modular backend services
- Shared solve contract across input modes
- Deterministic solving wherever possible
- LLM usage only where it adds value:
  - classification
  - fallback reasoning
  - explanation generation
- Human-in-the-loop review for OCR-based inputs

## Future Improvements

- improve OCR quality for math-heavy screenshots
- complete camera scan flow
- add more deterministic solvers
- improve category-specific frontend rendering
- support richer symbolic notation and math formatting
- add history, authentication, and saved solutions

## Resume-Friendly Summary

Developed a full-stack AI-powered math solver platform using FastAPI, React, SymPy, OCR, and open-source LLMs, supporting typed and image-based question inputs with deterministic solver pipelines for algebra, trigonometry, calculus, and set theory, along with modular backend routing and structured step-by-step explanation generation.
