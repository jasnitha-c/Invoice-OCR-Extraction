# Invoice Data Extraction with OCR

Reads an invoice image with OCR and extracts the key fields into structured JSON or CSV: vendor, invoice number, date, subtotal, tax and total.

> Demo version. It generates a **fake sample invoice**, so it contains no real or client documents.

## How it works
1. Tesseract OCR converts the invoice image to text.
2. Regular expressions find each field (several date formats and currency symbols are handled).
3. Results are printed as JSON and can be saved to CSV.

## Setup
Install the Tesseract program first:
- macOS: `brew install tesseract`
- Ubuntu: `sudo apt install tesseract-ocr`

Then:
```
pip install -r requirements.txt
python invoice_ocr.py --demo                    # make and read a sample invoice
python invoice_ocr.py invoice.png               # one invoice
python invoice_ocr.py invoices/ --csv out.csv   # a folder of invoices
python invoice_ocr.py --text invoice.txt        # parse text without OCR
```

## Example output
```
{ "vendor": "Sunrise Stationers Pvt Ltd", "invoice_number": "INV-2026-0042",
  "date": "12/11/2026", "subtotal": 1625.0, "tax": 292.5, "total": 1917.5 }
```

## Limitations
The sample invoice is clean and computer-generated. Photos, skewed scans and unusual layouts will need image pre-processing and rules adjusted per vendor.

## Tech stack
Python, Tesseract OCR (pytesseract), Pillow, pandas, regular expressions
