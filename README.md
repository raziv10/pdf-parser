# Portfolio Metrics Extraction

This project is a lightweight proof of concept for extracting key portfolio company metrics from PDF reporting packages.

The app reads PDF files from `data/landing/`, extracts a focused set of financial and operating metrics, normalizes the values, and writes structured CSV outputs for review.

The current metric scope includes:

| Category | Metrics |
|---|---|
| Growth | Revenue, ARR |
| Efficiency | Gross Margin |
| Cash Health | Cash Balance, Net Burn |
| Scale | Headcount |

The goal is not to perfectly parse every possible PDF. The goal is to demonstrate a clear and practical approach for turning semi-structured PDF reports into reviewable structured data.

The app produces three output files under `outputs/run_date=YYYY-MM-DD/`:

| Output file | Description |
|---|---|
| `processed_records.csv` | Tracks which PDF pages were processed and their status |
| `metrics_extracted.csv` | Contains extracted metrics, normalized values, confidence scores, and evidence snippets |
| `review_queue.csv` | Lists pages that may need manual review |

---

## How to Run

### Option 1: Run with Docker

From the project root, build the Docker image:

```bash
docker build -t pdf-parser .