"""Extract key fields from invoice images with OCR (Tesseract) and regex.

Usage:
    python invoice_ocr.py --demo                 # makes a sample invoice, then extracts it
    python invoice_ocr.py invoice.png            # one image
    python invoice_ocr.py invoices/ --csv out.csv  # a folder of images -> CSV
    python invoice_ocr.py --text invoice.txt     # parse already-extracted text (no OCR)

Requires the Tesseract program: `brew install tesseract` (macOS) or
`sudo apt install tesseract-ocr` (Linux).
"""
import argparse
import json
import re
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

CURRENCY = r"(?:[$\u20b9\u20ac\u00a3]|Rs\.?|INR|USD)?"
NUMBER = r"([\d,]+(?:\.\d{1,2})?)"
DATE_PATTERNS = [
    r"\d{4}-\d{2}-\d{2}",
    r"\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}",
    r"[A-Za-z]{3,9}\.? \d{1,2},? \d{4}",
    r"\d{1,2} [A-Za-z]{3,9}\.? \d{4}",
]


def ocr_image(path):
    import pytesseract  # imported here so --text mode works without Tesseract

    image = Image.open(path).convert("L")
    return pytesseract.image_to_string(image, config="--psm 6")


def find_amount(lines, labels, skip=()):
    """Return the first amount on a line that contains one of the labels."""
    for line in lines:
        low = line.lower()
        if any(s in low for s in skip):
            continue
        if any(label in low for label in labels):
            match = re.search(CURRENCY + r"\s*" + NUMBER + r"\s*$", line.strip())
            if match:
                return float(match.group(1).replace(",", ""))
    return None


def parse_invoice(text):
    """Turn raw OCR text into a dictionary of invoice fields."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    result = {"vendor": None, "invoice_number": None, "date": None,
              "subtotal": None, "tax": None, "total": None}

    for line in lines:  # vendor: first line that is not the word INVOICE
        if "invoice" not in line.lower():
            result["vendor"] = line
            break

    match = re.search(r"invoice\s*(?:no\.?|number|#)\s*[:#\-]?\s*([A-Za-z0-9][A-Za-z0-9\-/]*)", text, re.I)
    if match:
        result["invoice_number"] = match.group(1)

    date_regex = "|".join(f"(?:{p})" for p in DATE_PATTERNS)
    match = re.search(r"date\s*[:\-]?\s*(" + date_regex + ")", text, re.I) or re.search("(" + date_regex + ")", text)
    if match:
        result["date"] = match.group(1)

    result["subtotal"] = find_amount(lines, ["subtotal", "sub total"])
    result["tax"] = find_amount(lines, ["gst", "vat", "tax"])
    result["total"] = (
        find_amount(lines, ["grand total", "total due", "amount due"])
        or find_amount(lines, ["total"], skip=("subtotal", "sub total"))
    )
    return result


def make_sample_invoice(path):
    """Draw a fake invoice so the demo needs no real documents."""
    font = None
    for name in ["Arial.ttf", "Helvetica.ttc", "DejaVuSans.ttf",
                 "/System/Library/Fonts/Supplemental/Arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try:
            font = ImageFont.truetype(name, 30)
            break
        except OSError:
            continue
    font = font or ImageFont.load_default(size=30)
    rows = [
        "Sunrise Stationers Pvt Ltd", "INVOICE", "",
        "Invoice No: INV-2026-0042", "Date: 12/11/2026", "",
        "Item                Qty      Amount",
        "Notebook A5          10       450.00",
        "Gel Pens (box)        5       375.00",
        "Desk Organiser        2       800.00", "",
        "Subtotal                    1625.00",
        "GST 18%                      292.50",
        "Total                       1917.50",
    ]
    image = Image.new("RGB", (950, 640), "white")
    draw = ImageDraw.Draw(image)
    for i, row in enumerate(rows):
        draw.text((40, 30 + i * 41), row, fill="black", font=font)
    image.save(path)
    return path


def process(path):
    text = ocr_image(path)
    return {"file": Path(path).name, **parse_invoice(text)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("path", nargs="?", help="invoice image or folder of images")
    parser.add_argument("--demo", action="store_true", help="generate and process a sample invoice")
    parser.add_argument("--text", help="parse a text file instead of running OCR")
    parser.add_argument("--csv", help="also save results to this CSV file")
    args = parser.parse_args()

    if args.text:
        rows = [{"file": args.text, **parse_invoice(Path(args.text).read_text())}]
    elif args.demo:
        rows = [process(make_sample_invoice("sample_invoice.png"))]
    elif args.path:
        target = Path(args.path)
        files = sorted(p for p in target.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"}) \
            if target.is_dir() else [target]
        rows = [process(f) for f in files]
    else:
        parser.print_help()
        return

    print(json.dumps(rows, indent=2))
    if args.csv:
        pd.DataFrame(rows).to_csv(args.csv, index=False)
        print(f"Saved {len(rows)} row(s) to {args.csv}")


if __name__ == "__main__":
    main()
