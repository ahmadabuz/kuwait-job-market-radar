import os
import json
import time
import argparse
import hashlib
from pathlib import Path

import requests
import pandas as pd

API_URL = "https://jsearch.p.rapidapi.com/search-v2"
API_HOST = "jsearch.p.rapidapi.com"
CACHE_DIR = Path("cache")
CACHE_DIR.mkdir(exist_ok=True)

ROLES = [
    "account manager", "key account manager", "junior account manager",
    "data analyst", "business analyst", "data entry",
    "business development", "business development executive", "sales representative",
    "customer support", "customer support specialist", "technical support",
    "client services", "client relations", "relationship manager",
    "customer success", "customer success manager",
    "customer service", "call center agent", "sales executive",
]
PAGES_PER_ROLE = 3  # each page = 1 request (~10 jobs). 8 roles x 3 pages = 24 requests


def fetch(query: str, page: int) -> dict:
    """One API request, cached on disk so you never spend a request twice."""
    key = hashlib.md5(f"{query}|{page}".encode()).hexdigest()
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    api_key = os.environ.get("RAPIDAPI_KEY")
    if not api_key:
        raise SystemExit("Missing RAPIDAPI_KEY environment variable.")

    resp = requests.get(
        API_URL,
        headers={"X-RapidAPI-Key": api_key, "X-RapidAPI-Host": API_HOST},
        params={
            "query": query,
            "page": str(page),
            "num_pages": "1",
            "country": "kw",
            "date_posted": "month",
        },
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    cache_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    time.sleep(1)  # be polite to the API
    return data


def get_jobs(data: dict) -> list:
    d = data.get("data", [])
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        for v in d.values():
            if isinstance(v, list) and v and isinstance(v[0], dict) and "job_title" in v[0]:
                return v
    return []


def flatten(job: dict, role_query: str) -> dict:
    return {
        "role_query": role_query,
        "job_id": job.get("job_id"),
        "title": job.get("job_title"),
        "employer": job.get("employer_name"),
        "source": job.get("job_publisher"),
        "city": job.get("job_city"),
        "country": job.get("job_country"),
        "employment_type": job.get("job_employment_type"),
        "posted_at": job.get("job_posted_at_datetime_utc"),
        "description": job.get("job_description"),
        "apply_link": job.get("job_apply_link"),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="1 request to check Kuwait coverage")
    args = parser.parse_args()

    if args.test:
        data = fetch("account manager in Kuwait", 1)
        jobs = get_jobs(data)
        print(f"Returned {len(jobs)} jobs")
        for j in jobs[:10]:
            print("-", j.get("job_title"), "|", j.get("employer_name"),
                  "|", j.get("job_city"), "|", j.get("job_publisher"))
        return

    rows = []
    for role in ROLES:
        for page in range(1, PAGES_PER_ROLE + 1):
            data = fetch(f"{role} in Kuwait", page)
            jobs = get_jobs(data)
            print(f"{role} | page {page} | {len(jobs)} jobs")
            if not jobs:
                break
            rows.extend(flatten(j, role) for j in jobs)

    df = pd.DataFrame(rows)
    before = len(df)
    df = df.drop_duplicates(subset=["title", "employer"])

    # Postings come from the API's "last 30 days" filter; many have no posted date,
    # so record when we collected them instead.
    df["collected_at"] = pd.Timestamp.now().date()

    df.to_csv("kuwait_jobs_raw.csv", index=False, encoding="utf-8-sig")
    print(f"\nSaved {len(df)} unique Kuwait jobs (from {before} raw rows) -> kuwait_jobs_raw.csv")


if __name__ == "__main__":
    main()
