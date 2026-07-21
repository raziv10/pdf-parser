# Portfolio Metrics Extraction

## Overview

This project is a proof of concept for extracting key portfolio company metrics from PDFs.

The input is a folder of PDF files under `data/landing/`. The output is a set of CSV files under `outputs/run_date=YYYY-MM-DD/` containing extracted metrics, page processing status, and a review queue.

---

## Metrics Extracted

The current metric scope is limited by design:

| Category | Metrics |
|---|---|
| Growth | Revenue, ARR |
| Efficiency | Gross Margin |
| Cash Health | Cash Balance |
| Scale | Headcount |

For each extracted metric, it captures source file, page number, company name, reporting period, matched label, raw value, normalized value, confidence score, and snippet.

---

## How to Use It

### Option 1: Run with Docker

Build the Docker image from the project root:

```bash
docker build -t pdf-parser .
```

Run the parser:

```bash
docker run --rm \
  -v "$(pwd)/outputs:/app/outputs" \
  pdf-parser
```

The output files will be written to:

```text
outputs/run_date=YYYY-MM-DD/
```

If PDFs are added or changed in `data/landing/`, rebuild the Docker image:

```bash
docker build -t pdf-parser .
```

---

### Option 2: Run Locally with Python

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the pipeline:

```bash
python src/main.py
```

---

### Run Tests

Run tests:

```bash
pytest
```

The tests are intentionally small. They cover value normalization and the split-line extraction.

---

## Output Files

| File | Purpose |
|---|---|
| `processed_records.csv` | Shows which PDF pages were processed and their status |
| `metrics_extracted.csv` | Contains extracted metrics, normalized values, confidence scores, and evidence snippets |
| `review_queue.csv` | Lists pages that may need manual review |

---

## Project Structure

```text
pdf-parser/
├── Dockerfile
├── README.md
├── requirements.txt
├── config/
│   └── metrics.yaml
├── data/
│   └── landing/
│       └── *.pdf
├── outputs/
│   └── run_date=YYYY-MM-DD/
├── src/
│   ├── main.py
│   ├── pipeline.py
│   ├── pdf_reader.py
│   ├── extractor.py
│   ├── normalize.py
│   ├── output_writer.py
│   └── config_loader.py
└── tests/
    ├── conftest.py
    ├── test_extractor.py
    └── test_normalize.py
```

| File | Role |
|---|---|
| `src/main.py` | Entry point for running the pipeline |
| `src/pipeline.py` | Coordinates PDF discovery, extraction, and output records |
| `src/pdf_reader.py` | Reads PDF pages and classifies page extraction status |
| `src/extractor.py` | Finds configured metrics and extracts values |
| `src/normalize.py` | Converts raw values like $14.8M, 67%, and ($0.82M) into normalized values |
| `src/output_writer.py` | Writes CSV outputs |
| `src/config_loader.py` | Loads metric definitions from YAML |
| `config/metrics.yaml` | Stores metric names and label patterns |
| `tests/` | Small tests for core parsing logic |

---

## Approach

This as a crawl-phase proof of concept rather than a production PDF extraction platform.

The initial design was simple:

```text
PDF folder
→ text extraction
→ metric matching
→ value parsing
→ CSV output
```

During implementation, I found that PDF tables do not always extract as clean rows. A row that visually looks like this:

```text
Contracted ARR     $18.6M     $17.1M
```

may be extracted as:

```text
Contracted ARR
$18.6M
$17.1M
```

Because of that, I extended the extractor to support both same-line rows and split-line table cells. This made the output more reliable on the sample reporting packages while keeping the solution understandable.

The metric definitions live in `config/metrics.yaml`. When the extractor scans a PDF page, it checks each line against these configured patterns. If a pattern is found, it extracts the nearby value, normalizes it, and writes it to the output.

This can be extended by adding new metrics or new label variations to the YAML file without changing the Python code.

```yaml
metrics:
  revenue:
    metric_name: Revenue
    patterns:
      - total recognized revenue
      - recognized revenue
      - quarterly revenue
      - net revenue
      - platform revenue
      - gross transaction revenue
      - total billings
    value_type: currency
    preferred_unit: millions

```
---

## Library Choices

I considered several PDF extraction options before choosing a lightweight local-first approach.

| Tool / Library | Strength | Tradeoff | Decision |
|---|---|---|---|
| PyMuPDF | Fast, lightweight, good text extraction, simple install | Table structure is not always preserved | Used as the main PDF parser |
| pdfplumber | Stronger table and layout handling | More tuning needed per PDF layout | Future improvement |
| PyMuPDF4LLM | Useful for structured markdown-style extraction | More useful for RAG/document chunking than this POC | Not needed for first version |
| Unstructured | Good for document chunking and semantic pipelines | Heavier dependency | Not used in this lightweight POC |
| marker-pdf | Better layout search for some documents | Heavier and slower for POC | Future option |
| textract / OCR tools | Useful for scanned PDFs | Adds OCR dependencies and complexity | Future fallback |
| PDFQuery / tabula-style tools | Can help with table or coordinate-based extraction | Can be difficult to handle across varying layouts | Future option for specific templates |

I chose PyMuPDF because the first version needed to be simple, local, fast, and easy to implement. Since these PDFs contain financial reporting data, I avoided external APIs in the core POC.

---

## Assumptions

This POC assumes:

- Most PDFs are text-based rather than fully scanned images.
- The reports contain semi-structured financial or operating metric tables.
- A small set of high-value metrics is enough for a first pass.
- Metric names vary by company, so label patterns should be configurable.
- Extracted values should be reviewable before being used in final reporting.
- It is better to extract fewer values with evidence than many values with no traceability.

---

## Challenges and Solutions

| Challenge | Solution |
|---|---|
| PDF tables did not always extract as clean rows | Added support for split-line extraction where metric labels and values appear on separate lines |
| Metric labels vary across companies | Moved label patterns into `config/metrics.yaml` |
| Some lines contain numbers that are not metric values | Added value-only checks to avoid pulling numbers from commentary or footnotes |
| Negative financial values may appear in parentheses | Normalized values like ($0.82M) as negative numbers |
| Extraction may be uncertain | Added evidence snippets, confidence scores, and a review queue |

---

## Future Work

To make this more production-ready, I would add:

- OCR fallback for scanned PDFs.
- Stronger table extraction using pdfplumber or PyMuPDF table detection.
- Better company and section detection for multi-company summary PDFs.
- More validation rules across periods and metrics.
- A human review workflow for low-confidence records.
- Database or warehouse storage for extracted metrics.
- Airflow orchestration for scheduled processing.
- Monitoring for failed PDFs and extraction quality.
- Optional LLM or Document AI extraction after security and vendor review.

---

## Summary

This project implements a practical solution for portfolio metric extraction from PDFs.

It focuses on a small metric set, local processing, configurable rules, normalized outputs, and reviewable evidence. It is not intended to solve every PDF layout, but it provides a clear foundation for a more robust production workflow.
