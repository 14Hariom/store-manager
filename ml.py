import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

# 1. Make 180 days of sample sales
rng = np.random.default_rng(42)
dates = pd.date_range("2026-06-01", periods=180)
rows = []
for code, (product, base) in enumerate([("Rice", 20), ("Sugar", 12), ("Oil", 8)]):
    for d in dates:
        weekend = 1.5 if d.dayofweek >= 5 else 1.0
        rows.append([d, product, code, rng.poisson(base * weekend)])
df = pd.DataFrame(rows, columns=["Date", "Product", "Code", "Qty"])
df.to_csv("sample_sales.csv", index=False)

# 2. Features, using only past days
df["Weekday"] = df["Date"].dt.dayofweek
df["Day"] = df["Date"].dt.day
group = df.groupby("Product")["Qty"]
df["Last week"] = group.shift(7)
df["Avg 28"] = group.transform(lambda q: q.shift(1).rolling(28).mean())
df = df.dropna()

# 3. Train on older days, test on the last 30
cut = dates[-30]
train, test = df[df["Date"] < cut], df[df["Date"] >= cut]
features = ["Code", "Weekday", "Day", "Last week", "Avg 28"]

model = RandomForestRegressor(n_estimators=200, min_samples_leaf=5, random_state=42)
model.fit(train[features], train["Qty"])

# 4. Compare with the simple average (lower is better)
print("Average method error:", round(mean_absolute_error(test["Qty"], test["Avg 28"]), 2))
print("ML model error:", round(mean_absolute_error(test["Qty"], model.predict(test[features])), 2))
