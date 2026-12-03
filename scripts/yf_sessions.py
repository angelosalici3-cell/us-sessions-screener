#!/usr/bin/env python3
"""
Scarica da Yahoo Finance (yfinance) le barre a 5 minuti con premarket e after-hours
(massimo ~60 giorni di storico) e le aggrega in 3 candele al giorno:
premarket (4:00-9:30), regular (9:30-16:00), afterhours (16:00-20:00), ora di New York.

Il CSV prodotto ha il formato letto dalla web app.
(nel repository l'unione con lo storico e' fatta da merge_csv.py).

Uso:
  pip install yfinance pandas
  python yf_sessions.py AAPL,TSLA,NVDA sessioni.csv
"""
import os
import sys
import time

import pandas as pd
import yfinance as yf

NY = "America/New_York"


def aggregate(df, symbol):
    df = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if df.empty:
        return pd.DataFrame()
    idx = pd.DatetimeIndex(df.index)
    idx = idx.tz_localize("UTC").tz_convert(NY) if idx.tz is None else idx.tz_convert(NY)
    df.index = idx
    minutes = idx.hour * 60 + idx.minute
    df["session"] = pd.cut(
        minutes,
        bins=[4 * 60 - 1, 9 * 60 + 29, 16 * 60 - 1, 20 * 60 - 1],
        labels=["premarket", "regular", "afterhours"],
    )
    df = df.dropna(subset=["session"])
    df["date"] = df.index.date
    g = df.sort_index().groupby(["date", "session"], observed=True)
    out = g.agg(
        open=("Open", "first"),
        high=("High", "max"),
        low=("Low", "min"),
        close=("Close", "last"),
        volume=("Volume", "sum"),
    ).reset_index()
    out.insert(0, "symbol", symbol)
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    symbols = [s.strip().upper() for s in sys.argv[1].split(",") if s.strip()]
    outfile = sys.argv[2] if len(sys.argv) > 2 else "sessioni.csv"

    frames = []
    for sym in symbols:
        raw = pd.DataFrame()
        for attempt in range(3):  # Yahoo ogni tanto rifiuta: riprova con pausa crescente
            try:
                raw = yf.download(sym.replace(".", "-"), period="60d", interval="5m",
                                  prepost=True, auto_adjust=False, progress=False, threads=False)
            except Exception as e:  # rete, simbolo errato, blocchi di Yahoo
                print(f"{sym}: errore {e}")
            if not raw.empty:
                break
            time.sleep(2 * (attempt + 1))
        time.sleep(0.3)
        if isinstance(raw.columns, pd.MultiIndex):  # versioni recenti di yfinance
            raw.columns = raw.columns.get_level_values(0)
        res = aggregate(raw, sym)
        if res.empty:
            print(f"{sym}: nessun dato")
            continue
        frames.append(res)
        print(f"{sym}: {len(raw)} barre da 5 minuti -> {len(res)} candele di sessione")

    if not frames:
        sys.exit("Nessun dato scaricato.")
    new = pd.concat(frames)
    new["date"] = new["date"].astype(str)
    new["session"] = new["session"].astype(str)
    new["source"] = "yahoo"
    new = new.sort_values(["symbol", "date", "session"])
    new.to_csv(outfile, index=False)
    print(f"Salvato {outfile}: {len(new)} righe")


if __name__ == "__main__":
    main()
