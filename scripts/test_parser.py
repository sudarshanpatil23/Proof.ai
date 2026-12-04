
from pathlib import Path
import json

from core.document_parser import (
    parse_document_folder
)

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "documents"
REPORT_DIR = ROOT / "reports"

REPORT_DIR.mkdir(exist_ok=True)


def run():

    for folder in sorted(DATA_DIR.iterdir()):

        if not folder.is_dir():
            continue

        print("\n" + "=" * 60)
        print(f"CASE: {folder.name}")
        print("=" * 60)

        documents = parse_document_folder(folder)

        output = {}

        for name, document in documents.items():

            print(f"\nDocument: {document.filename}")
            print(f"Pages: {document.page_count}")
            print(f"SHA256: {document.sha256[:16]}...")

            for field, evidence_list in document.fields.items():

                for evidence in evidence_list:

                    print(
                        f"  {field}: {evidence.value} "
                        f"[Page {evidence.page}]"
                    )

            output[name] = document.model_dump()

        report_path = (
            REPORT_DIR /
            f"{folder.name}_parsed.json"
        )

        report_path.write_text(
            json.dumps(
                output,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        print(f"\nReport saved: {report_path.name}")

    print("\nDocument parsing completed.")


if __name__ == "__main__":
    run()
