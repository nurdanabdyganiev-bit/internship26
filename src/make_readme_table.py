import sys
import pandas as pd

mode = sys.argv[1] if len(sys.argv) > 1 else "diagnostic"
d = pd.read_csv(f"results/walkforward_delta_{mode}.csv")
names = {"wind": "Wind", "temp_humidity": "Temperature + humidity", "inversion": "Inversion",
         "pressure": "Pressure", "blh": "Boundary layer height"}
fmt = lambda r: f"{r['delta']:+.2f} [{r['ci_low']:+.2f}, {r['ci_high']:+.2f}]" + (" *" if r["reliable"] == "yes" else "")
print("| Group | Remove, winter | Add, winter | Remove, episodes | Add, episodes |")
print("|---|---|---|---|---|")
for g in names:
    cells = []
    for s in ["winter", "episode_p90"]:
        for k in ["leave_out", "add_in"]:
            r = d[(d["set"] == s) & (d["group"] == g) & d["kind"].str.startswith(k)].iloc[0]
            cells.append(fmt(r))
    print(f"| {names[g]} | " + " | ".join(cells) + " |")
for s in ["winter", "episode_p90"]:
    r = d[(d["set"] == s) & (d["group"] == "ALL weather")].iloc[0]
    print(f"\nAll weather vs base, {s} ({int(r['days'])} days): {fmt(r)}")