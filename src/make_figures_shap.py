from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

Path("figures").mkdir(exist_ok=True)
d = pd.read_csv("results/shap_diagnostic.csv")
d = d[d["kind"] == "group"]
t = d.groupby(["set", "name"])["mean_abs_shap"].mean().unstack("set")
share = 100 * t / t.sum()
order = ["pm25_history", "temp_humidity", "wind", "calendar", "inversion", "pressure", "blh"]
labels = {"pm25_history": "PM2.5 history", "temp_humidity": "Temperature + humidity", "wind": "Wind",
          "calendar": "Calendar", "inversion": "Inversion", "pressure": "Pressure", "blh": "Boundary layer height"}
y = np.arange(len(order))
fig, ax = plt.subplots(figsize=(8, 4.4))
ax.barh(y - 0.2, share.loc[order, "episode"], height=0.38, color="#C55A11", label="Episode days (1,309 h)")
ax.barh(y + 0.2, share.loc[order, "normal_winter"], height=0.38, color="#2E75B6", label="Other winter days (6,796 h)")
ax.set_yticks(y)
ax.set_yticklabels([labels[o] for o in order])
ax.invert_yaxis()
ax.set_xlabel("Share of mean |SHAP|, % (5 seeds, 4 winters)")
ax.set_title("A3: what the model uses, by feature group (weather at target hour)", fontsize=10)
ax.legend(fontsize=8, loc="lower right")
fig.tight_layout()
fig.savefig("figures/fig_shap_groups.png", dpi=200)
print("saved figures/fig_shap_groups.png")