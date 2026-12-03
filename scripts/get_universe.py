#!/usr/bin/env python3
"""Costruisce l'elenco dei ticker: S&P 500 + Nasdaq-100 + quelli extra di tickers.txt.

Le liste degli indici vengono scaricate ogni volta (restano aggiornate quando cambiano
i componenti). Scrive un ticker per riga in tickers_universe.txt, con il punto come
separatore di classe (BRK.B): lo script Yahoo lo converte da solo in BRK-B.

Uso: python scripts/get_universe.py [extra.txt] [output.txt]
"""
import io
import sys

import pandas as pd
import requests

UA = {"User-Agent": "Mozilla/5.0 (compatible; us-sessions-screener)"}


def get(url):
    r = requests.get(url, headers=UA, timeout=40)
    r.raise_for_status()
    return r.text


def norm(series):
    return [str(s).strip().upper().replace("-", ".") for s in series if isinstance(s, str) and s.strip()]


def sp500():
    try:
        df = pd.read_csv(io.StringIO(get(
            "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv")))
        return norm(df["Symbol"])
    except Exception as e:
        print(f"S&P 500: fallback Wikipedia ({e})", file=sys.stderr)
        t = pd.read_html(io.StringIO(get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies")))[0]
        return norm(t["Symbol"])


def nasdaq100():
    try:
        for t in pd.read_html(io.StringIO(get("https://en.wikipedia.org/wiki/Nasdaq-100"))):
            for col in ("Ticker", "Symbol"):
                if col in t.columns and 90 <= len(t) <= 110:
                    return norm(t[col])
        raise ValueError("tabella non trovata")
    except Exception as e:
        print(f"Nasdaq-100: fallback API Nasdaq ({e})", file=sys.stderr)
        j = requests.get("https://api.nasdaq.com/api/quote/list-type/nasdaq100", headers=UA, timeout=40).json()
        return norm([r["symbol"] for r in j["data"]["data"]["rows"]])


def main():
    extra_file = sys.argv[1] if len(sys.argv) > 1 else "tickers.txt"
    out_file = sys.argv[2] if len(sys.argv) > 2 else "tickers_universe.txt"
    sp, nq = sp500(), nasdaq100()
    print(f"S&P 500: {len(sp)} · Nasdaq-100: {len(nq)}")
    if len(sp) < 400:
        sys.exit("Lista S&P 500 incompleta: interrompo per non perdere titoli.")
    if len(nq) < 90:
        sys.exit("Lista Nasdaq-100 incompleta: interrompo per non perdere titoli.")
    try:
        extra = [l.strip().upper() for l in open(extra_file) if l.strip() and not l.startswith("#")]
    except FileNotFoundError:
        extra = []
    allsyms = sorted(set(sp) | set(nq) | set(extra))
    with open(out_file, "w") as f:
        f.write("\n".join(allsyms) + "\n")
    print(f"Totale ticker unici: {len(allsyms)} -> {out_file}")


if __name__ == "__main__":
    main()
