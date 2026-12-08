
from pathlib import Path
import hashlib
import re
import pymupdf

from core.schemas import (
    Evidence,
    DocumentPage,
    ParsedDocument
)


MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PAGES = 100


def normalize_field(field: str) -> str:
    return re.sub(
        r"[^a-z0-9]+",
        "_",
        field.lower().strip()
    ).strip("_")


def parse_pdf(file_path: str | Path) -> ParsedDocument:

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(path)

    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("PDF exceeds 10 MB limit.")

    raw_bytes = path.read_bytes()

    if not raw_bytes.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF signature.")

    fingerprint = hashlib.sha256(
        raw_bytes
    ).hexdigest()

    pages = []
    fields = {}

    with pymupdf.open(
        stream=raw_bytes,
        filetype="pdf"
    ) as document:

        if document.needs_pass:
            raise ValueError("Encrypted PDF not supported.")

        if len(document) > MAX_PAGES:
            raise ValueError("PDF page limit exceeded.")

        for page_index, page in enumerate(document):

            page_number = page_index + 1
            text = page.get_text(sort=True).strip()

            pages.append(
                DocumentPage(
                    page=page_number,
                    text=text
                )
            )

            current_key = None

            for line in text.splitlines():

                line = line.strip()

                if not line:
                    continue

                if ":" in line:

                    key, value = line.split(":", 1)

                    key = key.strip()
                    value = value.strip()

                    if not key or len(key) > 80:
                        current_key = None
                        continue

                    normalized = normalize_field(key)

                    evidence = Evidence(
                        document=path.name,
                        page=page_number,
                        field=normalized,
                        value=value,
                        excerpt=line
                    )

                    fields.setdefault(
                        normalized, []
                    ).append(evidence)

                    current_key = normalized

                elif current_key:

                    evidence = fields[current_key][-1]

                    evidence.value += " " + line
                    evidence.excerpt += "\n" + line

        if not any(page.text for page in pages):
            raise ValueError(
                "No extractable text. OCR required."
            )

    return ParsedDocument(
        filename=path.name,
        sha256=fingerprint,
        page_count=len(pages),
        pages=pages,
        fields=fields
    )


def parse_document_folder(
    folder_path: str | Path
) -> dict[str, ParsedDocument]:

    folder = Path(folder_path)

    if not folder.is_dir():
        raise FileNotFoundError(folder)

    documents = {}

    for path in sorted(folder.glob("*.pdf")):

        parsed = parse_pdf(path)

        documents[path.stem] = parsed

    return documents


def get_evidence(
    document: ParsedDocument,
    field: str
) -> list[Evidence]:

    return document.fields.get(
        normalize_field(field), []
    )


def get_value(
    document: ParsedDocument,
    field: str
) -> str | None:

    evidence = get_evidence(document, field)

    if not evidence:
        return None

    values = {
        item.value.strip()
        for item in evidence
    }

    if len(values) != 1:
        return None

    return next(iter(values))
