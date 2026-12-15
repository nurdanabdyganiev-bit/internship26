import sys
import pandas as pd

a, b = pd.read_csv(sys.argv[1]), pd.read_csv(sys.argv[2])
key = ["task", "model", "metric", "seed"]
m = a.merge(b, on=key, suffixes=("_a", "_b"), how="outer", indicator=True)
d = (m["value_a"] - m["value_b"]).abs()
print("rows only in one file:", int((m["_merge"] != "both").sum()))
print("max abs difference:", d.max())
print("REPRODUCED" if (m["_merge"] == "both").all() and d.max() < 1e-6 else "CHECK DIFFERENCES")