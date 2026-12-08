
from typing import Literal, Any
from pydantic import BaseModel, Field


class Evidence(BaseModel):
    document: str
    page: int = Field(ge=1)
    field: str
    value: str
    excerpt: str


class DocumentPage(BaseModel):
    page: int
    text: str


class ParsedDocument(BaseModel):
    filename: str
    sha256: str
    page_count: int
    pages: list[DocumentPage]
    fields: dict[str, list[Evidence]]


class Finding(BaseModel):
    code: str
    title: str
    description: str

    severity: Literal[
        "INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"
    ]

    status: Literal[
        "PASS", "FAIL", "UNKNOWN"
    ]

    evidence: list[Evidence] = Field(
        default_factory=list
    )

    financial_exposure: int = Field(
        default=0, ge=0
    )


class AgentResult(BaseModel):
    agent_name: str

    status: Literal[
        "PASS", "FAIL", "REVIEW"
    ]

    confidence: float | None = Field(
        default=None, ge=0, le=1
    )

    findings: list[Finding] = Field(
        default_factory=list
    )

    data: dict[str, Any] = Field(
        default_factory=dict
    )

    execution_time_ms: float = 0


class VerificationResult(BaseModel):
    case_id: str

    decision: Literal[
        "HOLD", "READY_FOR_HUMAN_REVIEW"
    ]

    claim_amount: int = 0
    financial_exposure: int = 0

    agent_results: list[AgentResult]

    human_approval_required: bool = True
