
from pathlib import Path
import json
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "documents"

DATA_DIR.mkdir(parents=True, exist_ok=True)


def create_pdf(folder, filename, title, fields):
    folder.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open()
    page = doc.new_page()

    page.insert_text(
        (50, 50),
        "SYNTHETIC DEMO DOCUMENT",
        fontsize=10,
        color=(0.6, 0, 0)
    )

    page.insert_text(
        (50, 90),
        title,
        fontsize=18
    )

    y = 130

    for key, value in fields.items():
        page.insert_textbox(
            pymupdf.Rect(50, y, 550, y + 42),
            f"{key}: {value}",
            fontsize=11
        )
        y += 44

        if y > 760:
            page = doc.new_page()
            y = 50

    doc.save(str(folder / filename))
    doc.close()


def generate_case(case_id, invalid=False):

    folder = DATA_DIR / case_id

    create_pdf(
        folder,
        "purchase_order.pdf",
        "Purchase Order",
        {
            "PO Number": "PO-DC-2026-001",
            "Supplier": "Demo Electrical Systems",
            "Equipment": "11 kV Switchgear",
            "Equipment ID": "SWG-001",
            "Batch Number": "BATCH-2026-001",
            "Drawing Revision": "REV-03",
            "Currency": "INR",
            "Total Value": 10000000
        }
    )

    create_pdf(
        folder,
        "contract.pdf",
        "Supplier Contract",
        {
            "Contract ID": "CON-001",
            "PO Number": "PO-DC-2026-001",
            "Contract Value": 10000000,
            "Advance Payment": "20 percent",
            "FAT Milestone": "30 percent",
            "Delivery Milestone": "40 percent",
            "Final Acceptance": "10 percent",
            "FAT Requirements": (
                "Passed FAT report, matching equipment ID, "
                "matching batch, approved drawing revision, "
                "material certificate and signed inspection."
            )
        }
    )

    create_pdf(
        folder,
        "fat_report.pdf",
        "Factory Acceptance Test Report",
        {
            "Report ID": "FAT-001",
            "PO Number": "PO-DC-2026-001",
            "Equipment ID": "SWG-001",
            "Batch Number": (
                "BATCH-2026-009" if invalid
                else "BATCH-2026-001"
            ),
            "Drawing Revision": (
                "REV-02" if invalid else "REV-03"
            ),
            "Insulation Test": "PASS",
            "Functional Test": "PASS",
            "Inspection Result": "PASS",
            "Inspector Sign-off": "SIGNED"
        }
    )

    create_pdf(
        folder,
        "material_certificate.pdf",
        "Material Certificate",
        {
            "Certificate ID": "MC-001",
            "PO Number": "PO-DC-2026-001",
            "Equipment ID": "SWG-001",
            "Batch Number": "BATCH-2026-001",
            "Certificate Status": "VALID"
        }
    )

    create_pdf(
        folder,
        "invoice.pdf",
        "Supplier Invoice",
        {
            "Invoice Number": (
                "INV-001" if invalid else "INV-002"
            ),
            "PO Number": "PO-DC-2026-001",
            "Milestone": "FAT",
            "Currency": "INR",
            "Claim Amount": 3000000
        }
    )

    payment_history = [
        {
            "invoice_number": "INV-001",
            "po_number": "PO-DC-2026-001",
            "milestone": "ADVANCE",
            "amount": 2000000,
            "status": "PAID"
        }
    ]

    with open(
        folder / "payment_history.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(payment_history, file, indent=4)

    print(f"Created: {case_id}")


if __name__ == "__main__":

    generate_case("case_001_invalid", invalid=True)
    generate_case("case_002_valid", invalid=False)

    print("\nProofPay AI dataset generated successfully.")
    print(f"Location: {DATA_DIR}")
