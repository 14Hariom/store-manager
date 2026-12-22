import os
import pandas as pd
import streamlit as st

FILE = "products.csv"

st.title("My Store Manager")
st.write("Sales, profit and billing for small shops")

# Load saved products
if os.path.exists(FILE):
    products = pd.read_csv(FILE)
else:
    products = pd.DataFrame(columns=["Product", "Buy Price", "Sell Price"])

# Form to add a product
st.header("Add Product")
with st.form("add_product", clear_on_submit=True):
    name = st.text_input("Product name")
    buy = st.number_input("Buying price (₹)", min_value=0.01, value=None)
    sell = st.number_input("Selling price (₹)", min_value=0.01, value=None)
    saved = st.form_submit_button("Save")

if saved:
    name = name.strip()
    if name == "" or buy is None or sell is None:
        st.error("Please fill in all three boxes")
    else:
        # Remove the old entry with the same name
        same = products["Product"].astype(str).str.lower() == name.lower()
        products = products[~same].reset_index(drop=True)
        products.loc[len(products)] = [name, buy, sell]
        products.to_csv(FILE, index=False)
        st.success(f"{name} saved")
        if sell < buy:
            st.warning("Selling price is lower than buying price")

# Show products with profit
st.header("Products")
table = products.copy()
profit = table["Sell Price"] - table["Buy Price"]
table["Profit (₹)"] = profit
table["Profit %"] = (profit / table["Buy Price"] * 100).astype(float).round(1)
table["Gross Margin %"] = (profit / table["Sell Price"] * 100).astype(float).round(1)
st.dataframe(table, hide_index=True)

# ---------- Sales ----------
from datetime import date, timedelta

SALES_FILE = "sales.csv"

if os.path.exists(SALES_FILE):
    sales = pd.read_csv(SALES_FILE)
else:
    sales = pd.DataFrame(columns=["Date", "Product", "Qty", "Total", "Profit"])

st.header("Add Sale")
if products.empty:
    st.info("Add a product first")
else:
    with st.form("add_sale", clear_on_submit=True):
        item = st.selectbox("Product", products["Product"])
        qty = st.number_input("Quantity", min_value=1, value=1)
        sale_date = st.date_input("Date", value=date.today())
        sold = st.form_submit_button("Save Sale")

    if sold:
        row = products[products["Product"] == item].iloc[-1]
        total = row["Sell Price"] * qty
        profit = (row["Sell Price"] - row["Buy Price"]) * qty
        sales.loc[len(sales)] = [str(sale_date), item, qty, total, profit]
        sales.to_csv(SALES_FILE, index=False)
        st.success(f"Sale saved: ₹{total:.2f}")

st.header("Sales Summary")
days = pd.to_datetime(sales["Date"]).dt.date
today = date.today()
periods = {
    "Today": today,
    "This week": today - timedelta(days=today.weekday()),
    "This month": today.replace(day=1),
}
for column, (label, start) in zip(st.columns(3), periods.items()):
    chosen = sales[(days >= start) & (days <= today)]
    column.metric(label + " sales", f"₹{chosen['Total'].sum():,.2f}")
    column.metric(label + " profit", f"₹{chosen['Profit'].sum():,.2f}")

if not sales.empty:
    st.subheader("Top selling products")
    st.bar_chart(sales.groupby("Product")["Qty"].sum().astype(int))
    
    # ---------- Billing ----------
BILL_FILE = "bills.csv"
st.header("GST Billing")

if "cart" not in st.session_state:
    st.session_state.cart = []

shop = st.text_input("Shop name", "My Store")
gstin = st.text_input("Shop GSTIN")

if not products.empty:
    with st.form("add_item", clear_on_submit=True):
        b_item = st.selectbox("Item", products["Product"])
        b_qty = st.number_input("Qty", min_value=1, value=1)
        hsn = st.text_input("HSN code")
        rate = st.selectbox("GST %", [0, 5, 18, 40])
        add = st.form_submit_button("Add to Bill")

    if add:
        row = products[products["Product"] == b_item].iloc[-1]
        st.session_state.cart.append({
            "Product": b_item, "HSN": hsn, "Qty": b_qty, "GST %": rate,
            "Total": float(row["Sell Price"]) * b_qty,
            "Profit": float(row["Sell Price"] - row["Buy Price"]) * b_qty,
        })

cart = st.session_state.cart
if cart:
    bill = pd.DataFrame(cart)
    st.dataframe(bill.drop(columns="Profit"), hide_index=True)

    if st.button("Generate Bill"):
        old = pd.read_csv(BILL_FILE) if os.path.exists(BILL_FILE) else pd.DataFrame()
        number = f"INV-{len(old) + 1:04d}"
        total = bill["Total"].sum()
        tax = (bill["Total"] - bill["Total"] / (1 + bill["GST %"] / 100)).sum()

        lines = [shop, f"GSTIN: {gstin}", f"Bill: {number}  Date: {date.today()}", ""]
        for i in cart:
            lines.append(f"{i['Product']} (HSN {i['HSN']}) x {i['Qty']} @ GST {i['GST %']}% = Rs.{i['Total']:.2f}")
        lines += ["", f"Taxable value: Rs.{total - tax:.2f}",
                  f"CGST: Rs.{tax / 2:.2f}", f"SGST: Rs.{tax / 2:.2f}",
                  f"Total: Rs.{total:.2f}"]
        st.session_state.last_bill = (number, "\n".join(lines))

        new = pd.DataFrame([{"Bill": number, "Date": str(date.today()), "Total": total}])
        pd.concat([old, new]).to_csv(BILL_FILE, index=False)

        for i in cart:
            sales.loc[len(sales)] = [str(date.today()), i["Product"], i["Qty"], i["Total"], i["Profit"]]
        sales.to_csv(SALES_FILE, index=False)

        st.session_state.cart = []
        st.rerun()

if "last_bill" in st.session_state:
    number, text = st.session_state.last_bill
    st.code(text)
    st.download_button("Download Bill", text, file_name=f"{number}.txt")
    
    # ---------- Pending Payments ----------
PAY_FILE = "payments.csv"
st.header("Pending Payments")

if os.path.exists(PAY_FILE):
    pay = pd.read_csv(PAY_FILE)
else:
    pay = pd.DataFrame(columns=["Date", "Customer", "Bill", "Paid", "Mode"])

with st.form("add_payment", clear_on_submit=True):
    customer = st.text_input("Customer name")
    amount = st.number_input("New bill amount (₹)", min_value=0.0)
    paid = st.number_input("Amount paid now (₹)", min_value=0.0)
    mode = st.selectbox("Payment mode", ["Cash", "UPI", "Not paid"])
    save_pay = st.form_submit_button("Save Payment")

if save_pay:
    if customer.strip() == "":
        st.error("Enter the customer name")
    elif mode == "Not paid" and paid > 0:
        st.error("Choose Cash or UPI for a paid amount")
    else:
        pay.loc[len(pay)] = [str(date.today()), customer.strip().title(), amount, paid, mode]
        pay.to_csv(PAY_FILE, index=False)
        st.success("Saved")

if not pay.empty:
    due = pay.groupby("Customer")[["Bill", "Paid"]].sum()
    due["Pending"] = due["Bill"] - due["Paid"]
    st.metric("Total pending", f"₹{due['Pending'].sum():,.2f}")
    st.dataframe(due[due["Pending"] != 0])

    st.subheader("Money received by mode")
    st.dataframe(pay[pay["Mode"] != "Not paid"].groupby("Mode")["Paid"].sum())
    
    # ---------- Restock Forecast ----------
import math

st.header("Restock Forecast (next 7 days)")

if sales.empty:
    st.info("Record some sales first")
else:
    history = sales.copy()
    history["Date"] = pd.to_datetime(history["Date"]).dt.date
    start = max(history["Date"].min(), date.today() - timedelta(days=29))
    history = history[(history["Date"] >= start) & (history["Date"] <= date.today())]
    days_count = (date.today() - start).days + 1

    forecast = history.groupby("Product")["Qty"].sum().reset_index()
    forecast["Avg per day"] = (forecast["Qty"] / days_count).astype(float).round(2)
    forecast["Need for 7 days"] = [math.ceil(q * 7 / days_count) for q in forecast["Qty"]]
    st.dataframe(forecast.rename(columns={"Qty": "Sold"}), hide_index=True)

    if days_count < 14:
        st.warning(f"Only {days_count} day(s) of data, so this is a rough estimate")
        