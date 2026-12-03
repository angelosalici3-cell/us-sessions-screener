#!/usr/bin/env python3
"""Unisce un CSV di sessioni nuovo in quello storico.

Uso: python merge_csv.py storico.csv nuovo.csv

Chiave: symbol+date+session. A parita' di chiave vince Alpaca su Yahoo (volumi piu'
affidabili); a parita' di fonte vince il dato piu' recente.
"""
import os
import sys

import pandas as pd

base, new = sys.argv[1], sys.argv[2]
frames = []
if os.path.exists(base):
    frames.append(pd.read_csv(base, dtype={"date": str}))
frames.append(pd.read_csv(new, dtype={"date": str}))
df = pd.concat(frames, ignore_index=True)
df["source"] = df.get("source", "yahoo")
df["source"] = df["source"].fillna("yahoo")
df["_prio"] = (df["source"] == "alpaca").astype(int)
df = df.sort_values("_prio", kind="stable")  # stable: l'ordine di arrivo resta dentro ogni fonte
df = df.drop_duplicates(subset=["symbol", "date", "session"], keep="last")
df = df.drop(columns="_prio").sort_values(["symbol", "date", "session"])
os.makedirs(os.path.dirname(base) or ".", exist_ok=True)
df.to_csv(base, index=False)
print(f"{base}: {len(df)} righe, {df['symbol'].nunique()} titoli")
