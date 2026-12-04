
import json

from core.document_parser import parse_pdf
from core.semantic_extractor import (
    extract_semantic_fields
)


document = parse_pdf(
    "data/documents/case_001_invalid/contract.pdf"
)

result = extract_semantic_fields(
    document,
    "contract"
)

print("\n--- GEMINI EXTRACTION REPORT ---\n")

print(
    json.dumps(
        result,
        indent=2,
        default=lambda obj: obj.model_dump()
    )
)
