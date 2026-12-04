# ProofPay AI

### Evidence-Based Supplier Payment Verification

Built for the Kaya AI Grand Challenge 2026
Track 03 - Vertical Agents

## Problem

High-value data center construction procurement involves
multiple contractual, technical and financial documents.

Manual verification can miss duplicate invoices, incorrect
equipment identities, incomplete milestones and excessive
payment claims.

## Solution

ProofPay AI uses five specialist agents to verify supplier
payment eligibility against contractual and technical evidence.

The system never executes payments. It recommends HOLD or
READY_FOR_HUMAN_REVIEW.

## Specialist Agents

1. Contract Intelligence Agent
2. Evidence Identity Agent
3. Milestone Verification Agent
4. Payment Reconciliation Agent
5. Independent Audit Agent

Each specialist is independently callable through MCP.

## Architecture

Documents -> PDF Parser -> Security Scanner
-> Optional Gemini Extraction -> Specialist Agents
-> Independent Financial Audit -> Verification Decision
-> Human Review and SQLite Audit History

## Key Features

- Cross-document evidence verification
- Page-level source citations
- Contractual milestone validation
- Duplicate invoice detection
- Excess payment detection
- Independent financial recalculation
- Prompt injection detection
- Document integrity verification
- Human approval workflow
- Persistent verification history
- MCP integration
- Interactive verification dashboard

## Technology Stack

- Python
- FastAPI
- Google Gemini
- Model Context Protocol (MCP)
- PyMuPDF
- Pydantic
- SQLite
- HTML, CSS and JavaScript

## Benchmark Results

| Metric | Deterministic | Hybrid AI |
|---|---:|---:|
| Correct decisions | 10/10 | 10/10 |
| Decision accuracy | 100% | 100% |
| Unsafe acceptances | 0 | 0 |
| Average latency | 40.75 ms | 16117.11 ms |
| P95 latency | 44.12 ms | 30181.61 ms |
| Target detection checks | 8/8 | 8/8 |
| Execution errors | 0 | 0 |
| AI extraction errors | N/A | 5 |
| Reported AI tokens | 0 | 25705 |

Both modes were evaluated on the same 10 synthetic scenarios.
These results do not establish real-world accuracy.

Hybrid extraction failures trigger conservative review
rather than automatic payment authorization.

## Financial Fault Injection

The independent audit detected an intentionally injected
eligible payment amount of INR 4,000,000 instead of the
correct INR 3,000,000.

Detected simulated discrepancy: INR 1,000,000.

This is a controlled demonstration, not actual customer savings.

## Installation

Create a Python virtual environment and install dependencies:

    python -m venv .venv
    python -m pip install -r requirements.txt

Configure the .env file using .env.example.
A Gemini API key is required for hybrid mode.

Generate the synthetic demonstration documents:

    python -m scripts.generate_dataset

Start the application:

    python -m uvicorn main:app --host 127.0.0.1 --port 8000

Dashboard: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

## MCP Server

    python mcp_server.py

Available tools:

- verify_contract
- verify_identity
- verify_milestone
- reconcile_payment
- audit_evidence
- verify_full_case

## Reproduce Benchmarks

    python -m scripts.generate_benchmark
    python -m scripts.run_benchmark
    python -m scripts.run_hybrid_benchmark

Hybrid benchmarking requires Gemini API access and may incur
API charges.

## Security Tests

    python -m scripts.test_financial_audit
    python -m scripts.test_security
    python -m scripts.test_security_workflow
    python -m scripts.test_human_review

## Current Limitations

- Synthetic benchmark dataset.
- FAT milestone verification is the current supported scope.
- Text-based PDFs only; OCR is not implemented.
- Hybrid extraction depends on external API availability.
- Prompt injection detection is pattern-based.
- Local prototype without production authentication.
- Source documents are not reverified before human approval.
- Duplicate human approval prevention is per verification run.
- No ERP, banking or payment execution integration.

## Vision

Enable evidence-based procurement decisions through
specialized AI agents, independent verification and
human-controlled financial workflows.
