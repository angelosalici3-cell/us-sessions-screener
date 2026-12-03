#!/usr/bin/env python3
"""
Scarica barre a 1 minuto da Alpaca (feed SIP, mercato USA completo) e le aggrega
in 3 candele per giorno: premarket, regular, afterhours (con volumi).

Uso:
  export APCA_API_KEY_ID=...
  export APCA_API_SECRET_KEY=...
  python us_sessions_daily.py AAPL,TSLA,NVDA 2024-01-01 2024-12-31 [output.csv]

Nota piano Free: i dati SIP sono accessibili solo se piu' vecchi di 15 minuti,
quindi la data di fine viene limitata automaticamente.
"""
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests

URL = "https://data.alpaca.markets/v2/stocks/bars"
NY = "America/New_York"


def fetch_minute_bars(symbol, start, end, key, secret):
    headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}
    params = {
        "symbols": symbol,
        "timeframe": "1Min",
        "start": start,
        "end": end,
        "feed": "sip",
        "adjustment": "split",
        "limit": 10000,
        "sort": "asc",
    }
    rows = []
    while True:
        r = requests.get(URL, headers=headers, params=params, timeout=60)
        if r.status_code == 429:  # rate limit (200/min sul piano Free)
            time.sleep(5)
            continue
        r.raise_for_status()
        data = r.json()
        rows.extend(data.get("bars", {}).get(symbol, []))
        token = data.get("next_page_token")
        if not token:
            break
        params["page_token"] = token
    return rows


def aggregate(rows):
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["t"] = pd.to_datetime(df["t"], utc=True).dt.tz_convert(NY)
    df = df.sort_values("t")
    minutes = df["t"].dt.hour * 60 + df["t"].dt.minute
    df["session"] = pd.cut(
        minutes,
        bins=[4 * 60 - 1, 9 * 60 + 29, 16 * 60 - 1, 20 * 60 - 1],
        labels=["premarket", "regular", "afterhours"],
    )
    df = df.dropna(subset=["session"])
    df["date"] = df["t"].dt.date
    df["pv"] = df["vw"] * df["v"]
    g = df.groupby(["date", "session"], observed=True)
    out = g.agg(
        open=("o", "first"),
        high=("h", "max"),
        low=("l", "min"),
        close=("c", "last"),
        volume=("v", "sum"),
        trades=("n", "sum"),
        pv=("pv", "sum"),
    ).reset_index()
    out["vwap"] = out["pv"] / out["volume"]
    return out.drop(columns="pv")


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    symbols = [x.strip().upper() for x in sys.argv[1].split(",") if x.strip()]
    start, end = sys.argv[2], sys.argv[3]
    outfile = sys.argv[4] if len(sys.argv) > 4 else "sessions.csv"
    key = os.environ["APCA_API_KEY_ID"]
    secret = os.environ["APCA_API_SECRET_KEY"]

    limit = datetime.now(timezone.utc) - timedelta(minutes=16)
    end_dt = min(pd.Timestamp(end, tz=NY) + pd.Timedelta(days=1), pd.Timestamp(limit))
    start_iso = pd.Timestamp(start, tz=NY).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    end_iso = end_dt.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")

    frames = []
    for sym in symbols:
        rows = fetch_minute_bars(sym, start_iso, end_iso, key, secret)
        out = aggregate(rows)
        if out.empty:
            print(f"{sym}: nessun dato")
            continue
        out.insert(0, "symbol", sym)
        out["source"] = "alpaca"
        frames.append(out)
        print(f"{sym}: {len(rows)} barre da 1 minuto -> {len(out)} candele di sessione")
    if frames:
        pd.concat(frames).to_csv(outfile, index=False)
        print(f"Salvato {outfile}")


if __name__ == "__main__":
    main()
