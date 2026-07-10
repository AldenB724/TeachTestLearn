# Abrasive Technologies competitor website finder

This repo includes a Python script that retrieves the top competitor websites for **Abrasive Technologies**.

## 1) Prerequisites

- Python 3.9+
- Internet access

## 2) Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 3) Run the script

```bash
python top_competitor_websites.py
```

Optional flags:

- `--query` custom search phrase
- `--limit` number of websites to return

Example:

```bash
python top_competitor_websites.py --query 'Abrasive Technologies competitors' --limit 10
```

## Notes

- Results depend on live search engine output and may change over time.
- If you receive network-related errors, confirm internet/proxy settings and retry.
