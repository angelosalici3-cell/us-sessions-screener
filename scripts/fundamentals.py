#!/usr/bin/env python3
"""Scarica da Yahoo Finance alcuni indicatori di solidita' finanziaria per ogni ticker
e li salva in docs/data/fundamentals.json (letto dalla web app).

Uso: python scripts/fundamentals.py tickers_universe.txt docs/data/fundamentals.json
"""
import json
import sys
import time
from datetime import datetime, timezone

import yfinance as yf

FIELDS = {
    "name": "longName", "sector": "sector", "industry": "industry",
    "marketCap": "marketCap", "cash": "totalCash", "debt": "totalDebt",
    "debtToEquity": "debtToEquity", "currentRatio": "currentRatio", "quickRatio": "quickRatio",
    "fcf": "freeCashflow", "ocf": "operatingCashflow", "ebitda": "ebitda",
    "revenue": "totalRevenue", "margin": "profitMargins", "roe": "returnOnEquity",
    "pe": "trailingPE", "fwdPe": "forwardPE", "beta": "beta",
}


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "tickers_universe.txt"
    out = sys.argv[2] if len(sys.argv) > 2 else "docs/data/fundamentals.json"
    syms = [l.strip().upper() for l in open(src) if l.strip() and not l.startswith("#")]
    data, failed = {}, []
    for sym in syms:
        info = {}
        for attempt in range(3):
            try:
                info = yf.Ticker(sym.replace(".", "-")).info or {}
            except Exception as e:
                print(f"{sym}: errore {e}")
            if info.get("longName") or info.get("marketCap"):
                break
            time.sleep(2 * (attempt + 1))
        if not info:
            failed.append(sym)
            continue
        data[sym] = {k: info.get(v) for k, v in FIELDS.items()}
        time.sleep(0.4)
    if not data:
        sys.exit("Nessun dato scaricato.")
    with open(out, "w") as f:
        json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "data": data},
                  f, separators=(",", ":"))
    print(f"{len(data)} titoli salvati in {out}; senza dati: {len(failed)}")


if __name__ == "__main__":
    main()
