from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, sync_playwright

BASE_URL = "https://sih.gov.in/sih2026PS"
ROOT = Path(__file__).resolve().parent
CACHE_DIR = ROOT / "cache"
LOG_DIR = ROOT / "logs"
OUTPUT_DIR = ROOT / "output"
FIELDS = (
    "serial_number", "ps_id", "title", "organization", "department", "category",
    "theme", "idea_count", "deadline", "description", "youtube_link", "dataset_link",
    "contact_information", "source_url", "scrape_status", "scraped_at",
)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def clean_text(value: str) -> str:
    return re.sub(r"[ \t\r\f\v]+", " ", value.replace("\xa0", " ")).strip()


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup.select("script, style, .close, button"):
        tag.decompose()
    for tag in soup.find_all(["br"]):
        tag.replace_with("\n")
    for tag in soup.find_all(["p", "div", "li", "tr", "h1", "h2", "h3", "h4"]):
        tag.insert_before("\n")
    lines = []
    for line in soup.get_text("\n").splitlines():
        line = clean_text(line)
        if line:
            lines.append(line)
    return "\n".join(lines)


def value_from_modal(modal: BeautifulSoup, label: str) -> str | None:
    for row in modal.select("table#settings tr"):
        header = row.find("th")
        if header and clean_text(header.get_text(" ", strip=True)).lower() == label.lower():
            cell = row.find("td")
            return clean_text(cell.get_text(" ", strip=True)) if cell else None
    return None


def html_from_modal(modal: BeautifulSoup, label: str) -> str:
    for row in modal.select("table#settings tr"):
        header = row.find("th")
        if header and clean_text(header.get_text(" ", strip=True)).lower() == label.lower():
            cell = row.find("td")
            return str(cell) if cell else ""
    return ""


def links_from_modal(modal: BeautifulSoup, label: str) -> list[str]:
    for row in modal.select("table#settings tr"):
        header = row.find("th")
        if header and clean_text(header.get_text(" ", strip=True)).lower() == label.lower():
            return [a.get("href") for a in row.find_all("a") if a.get("href")]
    return []


def parse_record(row_html: str, base_url: str) -> dict[str, Any]:
    row = BeautifulSoup(row_html, "lxml").find("tr")
    cells = row.find_all("td", recursive=False)
    title_link = row.find("a", attrs={"data-target": True})
    target = title_link.get("data-target", "") if title_link else ""
    modal = BeautifulSoup(str(row.find(id=target.lstrip("#"))), "lxml") if target else BeautifulSoup("", "lxml")
    text_cells = [clean_text(cell.get_text(" ", strip=True)) for cell in cells]
    ps_id = text_cells[4] if len(text_cells) > 4 else None
    description = html_to_text(html_from_modal(modal, "Description"))
    record: dict[str, Any] = {
        "serial_number": int(text_cells[0]) if text_cells and text_cells[0].isdigit() else None,
        "ps_id": ps_id,
        "title": clean_text(title_link.get_text(" ", strip=True)) if title_link else (text_cells[2] if len(text_cells) > 2 else None),
        "organization": text_cells[1] if len(text_cells) > 1 else None,
        "department": value_from_modal(modal, "Department"),
        "category": text_cells[3] if len(text_cells) > 3 else None,
        "theme": text_cells[6] if len(text_cells) > 6 else None,
        "idea_count": text_cells[5] if len(text_cells) > 5 else None,
        "deadline": text_cells[7] if len(text_cells) > 7 else None,
        "description": description or None,
        "youtube_link": links_from_modal(modal, "YouTube Link"),
        "dataset_link": links_from_modal(modal, "Dataset Link"),
        "contact_information": value_from_modal(modal, "Contact Information"),
        "source_url": f"{base_url}{target}" if target else base_url,
        "scrape_status": "success" if ps_id and title_link and description else "error",
        "scraped_at": now(),
    }
    if not ps_id or not title_link or not description:
        record["error"] = "Missing required ps_id, title, or complete description"
    return record


def cache_path(ps_id: str) -> Path:
    return CACHE_DIR / f"{ps_id}.json"


def read_cache(ps_id: str) -> dict[str, Any] | None:
    try:
        data = json.loads(cache_path(ps_id).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def write_cache(record: dict[str, Any]) -> None:
    CACHE_DIR.mkdir(exist_ok=True)
    cache_path(record["ps_id"]).write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")


def extract_records(page: Page, limit: int | None, requested_ps: str | None, force: bool) -> list[dict[str, Any]]:
    page.select_option('select[name="dataTablePS_length"]', "100")
    page.wait_for_timeout(250)
    records = []
    seen_ids: set[str] = set()
    page_number = 1
    while True:
        rows = page.locator("#dataTablePS > tbody > tr")
        for index in range(rows.count()):
            row = rows.nth(index)
            ps_match = re.search(r"SIH\d+", row.inner_text())
            if not ps_match:
                continue
            ps_id = ps_match.group(0).upper()
            if ps_id in seen_ids:
                continue
            seen_ids.add(ps_id)
            if requested_ps and ps_id != requested_ps.upper():
                continue
            cached = None if force else read_cache(ps_id)
            records.append(cached or parse_record(row.evaluate("e => e.outerHTML"), BASE_URL))
            if limit and len(records) >= limit:
                return records
        if requested_ps and records:
            return records

        next_button = page.locator("#dataTablePS_next")
        if not next_button.count() or "disabled" in (next_button.get_attribute("class") or ""):
            break
        next_button.click()
        page.wait_for_timeout(250)
        page_number += 1
        logging.info("reading DataTables page %s", page_number)
    return records


def make_outputs(records: list[dict[str, Any]]) -> dict[str, int]:
    OUTPUT_DIR.mkdir(exist_ok=True)
    ordered = sorted(records, key=lambda item: (item.get("serial_number") is None, item.get("serial_number") or 0, item.get("ps_id") or ""))
    (OUTPUT_DIR / "problem_statements.json").write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUTPUT_DIR / "problem_statements.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for record in ordered:
            writer.writerow({field: json.dumps(record.get(field), ensure_ascii=False) if isinstance(record.get(field), list) else record.get(field) for field in FIELDS})
    with (OUTPUT_DIR / "problem_statements.jsonl").open("w", encoding="utf-8") as f:
        for record in ordered:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    with (OUTPUT_DIR / "problem_statements.md").open("w", encoding="utf-8") as f:
        for record in ordered:
            f.write(f"## {record.get('ps_id') or 'Unknown'}: {record.get('title') or 'Untitled'}\n\n")
            for field in FIELDS:
                if field not in {"description", "title", "ps_id"} and record.get(field) not in (None, [], ""):
                    f.write(f"**{field.replace('_', ' ').title()}:** {record[field]}  \n")
            f.write("\n### Description\n\n" + (record.get("description") or "") + "\n\n")
    with (OUTPUT_DIR / "ai_documents.jsonl").open("w", encoding="utf-8") as f:
        for record in ordered:
            metadata = {k: record.get(k) for k in FIELDS if k not in {"description", "scraped_at"}}
            text = "\n".join(f"{key}: {record.get(key) or ''}" for key in ("ps_id", "title", "organization", "department", "category", "theme", "deadline", "description"))
            f.write(json.dumps({"id": record.get("ps_id"), "metadata": metadata, "text": text}, ensure_ascii=False) + "\n")
    ids = [r.get("ps_id") for r in ordered]
    duplicates = len(ids) - len(set(x for x in ids if x))
    return {"total": len(ordered), "success": sum(r.get("scrape_status") == "success" for r in ordered), "failures": sum(r.get("scrape_status") != "success" for r in ordered), "duplicates": duplicates, "missing_descriptions": sum(not r.get("description") for r in ordered)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape SIH 2026 problem statements")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--ps", help="Scrape one problem statement ID")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--headful", action="store_true")
    args = parser.parse_args()
    LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(filename=LOG_DIR / "scraper.log", level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cached: list[dict[str, Any]] = []
    if args.ps and not args.force:
        hit = read_cache(args.ps.upper())
        if hit:
            cached = [hit]
    if not cached:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=not args.headful)
            page = browser.new_page()
            for attempt in range(3):
                try:
                    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=60000)
                    page.locator("#dataTablePS").wait_for(state="attached", timeout=30000)
                    records = extract_records(page, args.limit, args.ps, args.force)
                    break
                except (PlaywrightTimeoutError, Exception) as exc:
                    logging.exception("attempt %s failed: %s", attempt + 1, exc)
                    if attempt == 2:
                        raise
                    time.sleep(2 ** attempt)
            browser.close()
        for record in records:
            if record.get("ps_id"):
                write_cache(record)
        cached = records
    summary = make_outputs(cached)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
