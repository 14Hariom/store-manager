# Store Manager for Small Shops

A Streamlit app for products, sales, profit, GST billing (practice format),
pending payments and a 7-day restock estimate.

## Run
```
pip install -r requirements.txt
python -m streamlit run app.py
```

## ML experiment (ml.py)
A Random Forest predicts daily sales, tested on the last 30 days of
synthetic data with a built-in weekend increase.

| Method | Mean absolute error (units) |
|---|---|
| 28-day average | 4.26 |
| Random Forest | 3.30 |

The model is not yet connected to the app, which uses a simple average.

