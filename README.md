# SIH Problem Statement Archive

> **Unofficial archive:** This repository is an independent community project and is not affiliated with, endorsed by, sponsored by, or officially connected to Smart India Hackathon (SIH), the Ministry of Education, Government of India, or any participating organization.
>
> **Content attribution:** Problem statements and other original materials remain the property of their respective rights holders. This repository does not claim ownership of third-party content.

This project collects and organizes publicly accessible Smart India Hackathon problem statements so students, educators, and future participants can discover, search, study, and analyze the types of themes, organizations, domains, and challenges that have appeared in SIH. It is an independent archival and reference project, not an official SIH publication.

## Why This Exists

Previous SIH problem statements can become difficult to find after an edition ends. Historical statements are useful for students preparing for future editions because they show recurring problem areas, domain terminology, expected formats, and the kinds of challenges organizations have presented.

This archive attempts to make those materials easier to discover and analyze. It does **not** claim to contain every problem statement ever published. Coverage depends on publicly accessible pages and archived material, and may change as source websites are updated or removed.

## What's Included

The current repository contains a scraper and generated outputs for **SIH 2026**. Earlier years are not currently included in this workspace.

Each normalized record currently contains:

| Field | Description |
| --- | --- |
| `serial_number` | Source table serial number |
| `ps_id` | Problem statement identifier, such as `SIH26001` |
| `title` | Problem statement title |
| `organization` | Organization listed by SIH |
| `department` | Department listed in the detail record |
| `category` | Software or hardware category from the source |
| `theme` | SIH theme from the source table |
| `idea_count` | Idea submission count shown by the source |
| `deadline` | Submission deadline shown by the source |
| `description` | Extracted detailed problem statement content |
| `youtube_link` | YouTube links found in the detail record |
| `dataset_link` | Dataset links found in the detail record |
| `contact_information` | Contact information, when supplied by the source |
| `source_url` | Original SIH page and record anchor |
| `scrape_status` | `success` or `error` |
| `scraped_at` | UTC timestamp for the extraction |

Missing source fields are represented as `null` or an empty array. The scraper does not invent or summarize source content.

## Repository Structure

```text
ps-scraper/
├── README.md
├── .gitignore
├── requirements.txt
├── scraper.py
├── cache/                         # Per-problem cache files; locally generated
├── logs/                          # Scraper logs; locally generated
└── output/                        # Generated archive formats
    ├── problem_statements.json
    ├── problem_statements.csv
    ├── problem_statements.jsonl
    ├── problem_statements.md
    └── ai_documents.jsonl
```

The `.venv/` directory may also exist locally for the Python environment. Cache and log files are not source data and are excluded from normal version control. This workspace does not currently contain `data/2023`, `data/2024`, `data/2025`, `docs/sources.md`, or a `LICENSE` file.

## Dataset

The current generated dataset contains **SIH 2026** records collected from the public SIH problem statements page. The scraper has traversed the page's client-side pagination and generated 226 records in the current run. Counts may change when the official page changes.

Available formats:

- `output/problem_statements.json`: canonical UTF-8 JSON array
- `output/problem_statements.csv`: UTF-8 CSV with one normalized record per row
- `output/problem_statements.jsonl`: one JSON record per line
- `output/problem_statements.md`: human-readable record sections
- `output/ai_documents.jsonl`: self-contained documents with `id`, `metadata`, and embedding-friendly `text`

Example record, abbreviated to the principal fields:

```json
{
  "serial_number": 1,
  "ps_id": "SIH26001",
  "title": "AI-Based early warning and landslide Risk Monitoring System in NER",
  "organization": "Ministry of Development of North Eastern Region (MDoNER)",
  "department": "Ministry of Development of North Eastern Region (MDoNER)",
  "category": "Software",
  "theme": "Disaster Management",
  "idea_count": "0/500",
  "deadline": "20 September 2026",
  "description": "Background: ...",
  "youtube_link": [" "],
  "dataset_link": [],
  "contact_information": null,
  "source_url": "https://sih.gov.in/sih2026PS#ViewProblemStatement26001",
  "scrape_status": "success",
  "scraped_at": "2026-08-21T14:08:24.408382+00:00"
}
```

Use standard tools to search and filter the data. For example, JSON can be queried with Python's `json` module, CSV with `csv` or spreadsheet tools, and JSONL can be processed line by line for indexing or RAG pipelines. The archive was collected from publicly accessible sources; wording, links, availability, and metadata may be incomplete or outdated if the original source changes.

## Sources

The current source page is:

- [SIH 2026 Problem Statements](https://sih.gov.in/sih2026PS)

The source page contains table metadata and detailed problem statement records. This repository's contribution is its organization, indexing, normalization, scraper, and output tooling. The original problem-statement text, names, logos, links, and other third-party material remain associated with their respective rights holders.

## Disclaimer

This is an independent, unofficial community archive. It is not affiliated with, endorsed by, sponsored by, or otherwise officially connected with Smart India Hackathon (SIH), the Ministry of Education, Government of India, or any organization whose problem statements appear in this repository.

The problem statements and associated original content remain the property of their respective rights holders. This repository does not claim ownership of that material. Information is provided for educational, archival, research, and reference purposes. Verify important information against official SIH or organization sources. Availability, wording, links, and other details may change when original websites are updated or removed.

## For Future SIH Participants

Students can use the archive to:

1. Browse statements from available previous editions.
2. Search by domain, theme, organization, or category.
3. Identify recurring problem areas and technology contexts.
4. Study how problem statements are structured and written.
5. Use historical statements as practice material.
6. Avoid assuming that a previous problem will appear again.
7. Read the current year's official SIH documentation and problem statements before preparing a submission.

Historical statements support preparation and analysis; they are not predictions of future SIH problems.

## Scraper

The scraper in `scraper.py` uses Playwright to load the public page, inspect its client-side DataTables pagination, and parse the detailed Bootstrap modal associated with each record. It processes pages sequentially, uses per-record cache files, retries page loading, and preserves failed records instead of silently discarding them.

Use the scraper responsibly. Respect applicable website terms, `robots.txt`, rate limits, and access controls. It must not be used to bypass authentication, CAPTCHAs, access restrictions, or other technical protections.

### Setup

The project expects Python 3.13 and a local virtual environment:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
```

### Usage

```powershell
python scraper.py
python scraper.py --limit 5
python scraper.py --ps SIH26069
python scraper.py --force
python scraper.py --headful
```

Normal runs reuse `cache/<ps_id>.json`. Use `--force` to ignore cached records. Logs are written to `logs/scraper.log`. Generated files are written to `output/`.

## Contributing

Contributions are welcome. Contributors can report missing years or statements, correct metadata, add legitimate public source references, improve the scraper, or improve documentation. Please include the relevant source URL or other public reference with corrections and additions. Do not submit private or access-controlled material.

## Issues / Removal Requests

Copyright holders, SIH representatives, participating organizations, and other relevant parties may open an issue or contact the maintainer through the repository's hosting platform regarding material they believe should be corrected, attributed, linked differently, or removed. Requests should identify the affected record and provide enough information to review the request.

## License

No license file is currently included in this workspace. Any future license should be understood to apply only to original repository code and documentation, unless explicitly stated otherwise. Third-party SIH problem statements and associated original content are not relicensed by this project and remain subject to the rights and terms of their respective owners.

## Copyright / Attribution

Original problem statements belong to their respective rights holders. This repository is an independent archive and reference project; users should consult the original source where available and verify current information before relying on it. A rights holder who believes material has been reproduced improperly may contact the maintainer through the repository's issue or contact channel.

---

**Unofficial archive. Always refer to official SIH sources for the current edition.**
