#!/usr/bin/env python3
"""Retrieve top competitor websites for Abrasive Technologies.

Local setup:
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

Usage:
    python top_competitor_websites.py
    python top_competitor_websites.py --query 'Abrasive Technologies competitors' --limit 10
"""

from __future__ import annotations

import argparse
import sys
from urllib.parse import urlparse

from duckduckgo_search import DDGS

DEFAULT_QUERY = '"Abrasive Technologies" competitors'
DEFAULT_LIMIT = 10
OWN_DOMAIN_KEYWORDS = {"abrasive-tech", "abrasivetech", "abrasive technologies"}


def domain_from_url(url: str) -> str:
    """Normalize URL into a bare domain name."""
    parsed = urlparse(url)
    domain = parsed.netloc.lower().strip()
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


def is_own_domain(domain: str) -> bool:
    """Return True if domain appears to be owned by Abrasive Technologies."""
    return any(keyword in domain for keyword in OWN_DOMAIN_KEYWORDS)


def search_competitor_domains(query: str, limit: int) -> list[str]:
    """Search DuckDuckGo and return up to `limit` unique competitor domains."""
    domains: list[str] = []
    seen: set[str] = set()

    # Pull extra raw results so we can filter duplicates/non-competitor entries.
    raw_limit = max(limit * 5, 25)

    with DDGS() as ddgs:
        for result in ddgs.text(query, max_results=raw_limit):
            url = result.get("href", "")
            if not url:
                continue

            domain = domain_from_url(url)
            if not domain or domain in seen or is_own_domain(domain):
                continue

            seen.add(domain)
            domains.append(domain)

            if len(domains) >= limit:
                break

    return domains


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Retrieve the top competitor websites for Abrasive Technologies."
    )
    parser.add_argument(
        "--query",
        default=DEFAULT_QUERY,
        help="Search query used to find competitor websites.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help="Number of competitor websites to return (default: 10).",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.limit <= 0:
        print("--limit must be a positive integer.", file=sys.stderr)
        return 2

    try:
        domains = search_competitor_domains(args.query, args.limit)
    except Exception as exc:  # noqa: BLE001
        print("Failed to retrieve competitor websites.", file=sys.stderr)
        print(f"Reason: {exc}", file=sys.stderr)
        print(
            "Tip: verify internet access and update dependencies with `pip install -U -r requirements.txt`.",
            file=sys.stderr,
        )
        return 1

    if not domains:
        print("No competitor websites found. Try a broader query.")
        return 0

    print(f"Top {len(domains)} competitor websites for Abrasive Technologies:")
    for idx, domain in enumerate(domains, start=1):
        print(f"{idx}. {domain}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
