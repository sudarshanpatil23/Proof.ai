# ProofPay AI

### Evidence-First Procurement Payment Intelligence

ProofPay AI is a multi-agent procurement verification platform
designed to identify unsupported supplier payment claims,
contractual discrepancies, duplicate invoices, and technical
evidence mismatches before human payment authorization.

## Business Problem

High-value construction and data center procurement involves
multiple contractual, technical, and financial documents.

Manual verification creates risks such as:

- Duplicate supplier payments
- Incorrect milestone payments
- Contractual non-compliance
- Equipment and batch identity mismatches
- Unverified inspection evidence
- Inconsistent financial calculations

ProofPay AI brings these verification activities into a single,
auditable decision-support workflow.

## Core Capabilities

- Dynamic procurement document upload
- Multi-agent evidence verification
- Cross-document identity validation
- Contractual milestone verification
- Duplicate invoice detection
- Payment reconciliation
- Independent financial audit
- Source-grounded PDF citations
- Document integrity checks
- Prompt injection screening
- Decision intelligence dashboard
- Risk findings and recommended actions
- Persistent verification history
- Human approval and rejection workflow
- JSON report export
- MCP-compatible agent tools
- Optional Gemini-assisted semantic extraction

## Multi-Agent Architecture

```mermaid
flowchart TD
    A[Procurement Documents] --> B[Document Parsing]
    B --> C[Security Screening]
    C --> D[Contract Intelligence Agent]
    C --> E[Evidence Identity Agent]
    D --> F[Milestone Verification Agent]
    D --> G[Payment Reconciliation Agent]
    E --> H[Independent Audit Agent]
    F --> H
    G --> H
    H --> I[Decision Engine]
    I --> J[HOLD]
    I --> K[READY FOR HUMAN REVIEW]
    J --> L[Decision Intelligence Dashboard]
    K --> L
    L --> M[Verification History]
    M --> N[Human Review]
```

## Specialist Agents

| Agent | Responsibility |
|---|---|
| Contract Intelligence | Contract value, PO consistency and milestone terms |
| Evidence Identity | Equipment, batch and drawing revision verification |
| Milestone Verification | FAT and inspection compliance |
| Payment Reconciliation | Duplicate invoices and contractual payment limits |
| Independent Audit | Citation validation and independent financial checks |

## Supported Documents

The verification workspace accepts six documents:

1. Purchase Order - PDF
2. Contract Agreement - PDF
3. Factory Acceptance Test Report - PDF
4. Material Certificate - PDF
5. Supplier Invoice - PDF
6. Previous Payment History - JSON

Maximum upload size: 5 MB per file.

The current implementation supports structured, text-based
procurement documents and FAT milestone verification.

## Decision Policy

### HOLD

Returned when required evidence fails verification, financial
discrepancies are detected, or unresolved uncertainty exists.

### READY_FOR_HUMAN_REVIEW

Returned when the supported verification checks pass.

This status does not authorize or execute a payment.

All payment decisions require human authorization.

## Verification Modes

### Deterministic Verification

Rule-based document validation, financial calculations,
identity matching and independent audit.

Uploaded documents currently use this mode.

### Hybrid AI Verification

Optional Gemini-assisted semantic extraction for supported
sample-case workflows.

AI-generated extraction is checked against source document text.
The language model does not independently authorize payments.

## Demonstration Scenario

| Metric | Value |
|---|---:|
| Contract value | INR 10,000,000 |
| Supplier claim | INR 3,000,000 |
| Previous payments | INR 2,000,000 |
| Recommended payment hold | INR 3,000,000 |

Detected discrepancies:

- Equipment batch mismatch
- Drawing revision mismatch
- Previously recorded invoice number

Final decision: HOLD.

These values represent a synthetic demonstration scenario,
not verified customer savings or actual financial losses.

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| Validation | Pydantic |
| Document Processing | PyMuPDF |
| AI Integration | Google Gemini |
| Agent Interface | Model Context Protocol |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |
| Financial Calculations | Python Decimal |
| Testing | Pytest |

## Project Structure

```text
ProofPayAI/
  agents/
  core/
  data/
    documents/
  scripts/
  reports/
  static/
    index.html
  tests/
  main.py
  mcp_server.py
  requirements.txt
  README.md
  .gitignore
```

## Local Installation

Clone the repository:

```bash
git clone https://github.com/sudarshanpatil23/Proof.ai.git
cd Proof.ai
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Activate on Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8083
```

Dashboard:

http://127.0.0.1:8083

Interactive API documentation:

http://127.0.0.1:8083/docs

## Optional AI Configuration

For hybrid AI verification, configure the following environment
variables locally:

```env
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=your_supported_model
```

Never commit API keys or private environment files.

Deterministic verification does not require an LLM API key.

## API Reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Service health |
| GET | /api/cases | Available sample cases |
| POST | /api/verify | Sample-case verification |
| POST | /api/verify-upload | Uploaded document verification |
| GET | /api/history | Verification history |
| GET | /api/history/{run_id} | Saved verification report |
| GET | /api/history/{run_id}/review | Human review status |
| POST | /api/history/{run_id}/review | Record human decision |

## MCP Integration

Start the MCP server:

```bash
python mcp_server.py
```

The MCP interface exposes specialist procurement verification
tools and a complete verification workflow.

## Security and Trust

ProofPay AI implements:

- PDF signature and file-size validation
- Temporary uploaded-document processing
- Document SHA-256 integrity checks
- Prompt injection screening
- Independent financial calculations
- Report integrity verification
- Human review safeguards
- Automatic payment execution disabled

These controls provide prototype-level safeguards and do not
constitute a complete enterprise security certification.

## Testing

Run the available test suite:

```bash
python -m pytest tests -q
```

The project includes synthetic scenarios covering compliant
claims, duplicate invoices, excessive claims, identity mismatches,
inspection failures and suspicious document instructions.

Synthetic benchmark results must not be interpreted as
real-world procurement accuracy.

## Current Limitations

- Structured text-based PDFs are currently supported.
- Scanned documents and arbitrary layouts require further work.
- FAT milestone verification is the current supported scope.
- Uploaded payment history is not independently authenticated.
- Production authentication and tenant isolation are required.
- Source re-verification before approval requires further work.
- SQLite is intended for the current prototype.
- No automatic payment execution or ERP integration.
- Public demonstrations must use non-confidential documents.

## Future Roadmap

- Enterprise authentication and role-based access control
- ERP and trusted payment ledger integrations
- OCR and advanced document understanding
- Configurable contractual milestone policies
- Secure evidence storage and retention
- Multi-tenant procurement workspaces
- Production monitoring and evaluation

## Project Status

Functional procurement verification prototype designed for
controlled demonstrations and further enterprise development.

## Challenge

Kaya AI Grand Challenge

Track 03 - Vertical Agents

## Author

Sudarshan Bhaskar Patil

ProofPay AI - Evidence-first decisions for safer procurement.

