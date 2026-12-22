from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

Path("figures").mkdir(exist_ok=True)
order = ["wind", "temp_humidity", "inversion", "pressure", "blh"]
labels = {"wind": "Wind", "temp_humidity": "Temperature + humidity", "inversion": "Inversion",
          "pressure": "Pressure", "blh": "Boundary layer height"}
titles = {"diagnostic": "weather at the target hour (diagnostic mode)",
          "strict": "weather known at issue time (strict mode)"}
BLUE, ORANGE = "#2E75B6", "#C55A11"

for mode in ["diagnostic", "strict"]:
    d = pd.read_csv(f"results/walkforward_delta_{mode}.csv")
    t = pd.read_csv(f"results/dm_{mode}.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), sharey=True)
    for ax, (s, name) in zip(axes, [("winter", "All winter days"), ("episode_p90", "Episode days (P90)")]):
        sub = d[d["set"] == s]
        n = int(sub["days"].iloc[0])
        y = np.arange(len(order))
        bars = []
        for off, kind, col in [(-0.2, "add_in", BLUE), (0.2, "leave_out", ORANGE)]:
            r = sub[sub["kind"].str.startswith(kind)].set_index("group").loc[order]
            ax.barh(y + off, r["delta"], height=0.38, color=col,
                    xerr=[r["delta"] - r["ci_low"], r["ci_high"] - r["delta"]],
                    error_kw=dict(ecolor="black", lw=1, capsize=2))
            bars.append((off, kind, r))
        ax.axvline(0, color="black", lw=0.8)
        xl = ax.get_xlim()
        ax.set_xlim(xl[0], xl[1] + 0.08 * (xl[1] - xl[0]))
        pad = 0.015 * (ax.get_xlim()[1] - ax.get_xlim()[0])
        for off, kind, r in bars:
            tt = t[(t["set"] == s) & t["comparison"].str.startswith(kind + " ")].copy()
            tt["group"] = tt["comparison"].str.split(" ", n=1).str[1]
            p = tt.set_index("group")["p_holm"]
            for i, g in enumerate(order):
                if g in p.index and p[g] < 0.05:
                    ax.text(max(r.loc[g, "ci_high"], r.loc[g, "delta"]) + pad, i + off, "*",
                            va="center", ha="left", fontsize=15, fontweight="bold")
        ax.set_yticks(y)
        ax.set_yticklabels([labels[g] for g in order])
        ax.invert_yaxis()
        ax.set_title(f"{name} ({n} days)", fontsize=10)
        ax.set_xlabel("Change in MAE, ug/m3 (95% block-bootstrap CI)", fontsize=9)
    fig.legend(handles=[Patch(color=BLUE, label="Group added to base (MAE decrease)"),
                        Patch(color=ORANGE, label="Group removed from full model (MAE increase)")],
               loc="lower center", ncol=2, fontsize=9, frameon=False, bbox_to_anchor=(0.5, 0.045))
    fig.text(0.5, 0.012, "* significant after Holm correction (Diebold-Mariano test, 5%)", ha="center", fontsize=8.5)
    fig.suptitle(f"A3: ERA5 feature-group ablation, {titles[mode]}", fontsize=11)
    fig.tight_layout(rect=[0, 0.1, 1, 0.95])
    out = f"figures/fig_ablation_{mode}_final.png"
    fig.savefig(out, dpi=200)
    print("saved", out)
    