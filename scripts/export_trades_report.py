# scripts/export_trades_report.py
import sqlite3, pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt
import json, os

DB = os.getenv("TRADE_DB", "trades_demo.sqlite")
OUTDIR = Path("reports")
OUTDIR.mkdir(exist_ok=True)

conn = sqlite3.connect(DB)
df = pd.read_sql_query("SELECT * FROM orders_log ORDER BY ts ASC", conn)
if df.empty:
    print("No logged orders found in", DB)
    exit(0)

# parse JSON fields
def safe_json_load(x):
    try:
        return json.loads(x)
    except Exception:
        return x

df["request_parsed"] = df["request"].apply(safe_json_load)
df["result_parsed"] = df["result"].apply(safe_json_load)

# create basic trades table: if result has 'order' or 'price' fields extract them
def extract_trade(r):
    if isinstance(r, dict):
        return {
            "retcode": r.get("retcode"),
            "order": r.get("order"),
            "price": r.get("price") or r.get("result_price") or None,
            "volume": r.get("volume") or (r.get("lots") if "lots" in r else None),
            "comment": r.get("comment") or "",
        }
    return {}

trades = df["result_parsed"].apply(extract_trade).apply(pd.Series)
full = pd.concat([df, trades], axis=1)
csv_path = OUTDIR / "trades_log.csv"
full.to_csv(csv_path, index=False)
print("Wrote CSV:", csv_path)

# build equity curve assuming 'price' and 'volume' and direction inside request
# This is heuristic — adjust to your recorded shape.
# We'll create a simple cumulative pnl simulation if possible.
pnl = []
cum = 0.0
timestamps = []
for idx, row in full.iterrows():
    req = row["request_parsed"]
    res = row["result_parsed"]
    # try to compute PnL if result shows profit or if request had simulated pnl:
    profit = None
    if isinstance(res, dict):
        profit = res.get("profit") or res.get("commission") or None
    # fallback: ignore; just plot number of trades over time
    timestamps.append(pd.to_datetime(row["ts"], unit='s'))
    pnl.append(cum + (profit if profit else 0.0))
    cum = pnl[-1] if pnl else cum

plt.figure(figsize=(10,5))
plt.plot(timestamps, pnl, marker='o')
plt.title("Equity / Trade count proxy")
plt.xlabel("Time")
plt.ylabel("Cumulative (proxy)")
plt.grid(True)
plt.tight_layout()
plt.savefig(OUTDIR / "equity_curve.png")
print("Saved equity curve:", OUTDIR / "equity_curve.png")

# Simple HTML report
html = f"""
<html><head><title>Bot Run Report</title></head><body>
<h1>Bot Run Report</h1>
<p>DB: {DB}</p>
<p>Number of logged events: {len(full)}</p>
<img src="equity_curve.png" alt="equity"/>

<h2>Trades (first 100 rows)</h2>
{full.head(100).to_html(index=False)}
</body></html>
"""
open(OUTDIR / "report.html","w",encoding="utf8").write(html)
print("Wrote HTML report to", OUTDIR / "report.html")
