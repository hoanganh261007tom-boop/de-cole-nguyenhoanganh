import os, time, heapq
import pandas as pd

FOLDER = r"C:\Users\AsusZenBook\Downloads\Data_Module_01_GlobalMart\Data_Module_01_GlobalMart\raw_data"
orders   = pd.read_csv(os.path.join(FOLDER, "orders_raw.csv"), dtype=str)
products = pd.read_csv(os.path.join(FOLDER, "products.csv"),   dtype=str)
customers= pd.read_csv(os.path.join(FOLDER, "customers.csv"),  dtype=str)
blacklist = set()
with open(os.path.join(FOLDER, "blacklist_customers.txt"), encoding="utf-8") as f:
    for line in f:
        if line.strip():
            blacklist.add(line.strip())

print(f"orders={len(orders):,}  products={len(products):,}  "
      f"customers={len(customers):,}  blacklist={len(blacklist):,}")
print(orders.head(3))

t1= time.perf_counter()
products["category"] = products["category"].astype(str).str.strip().str.title()
print("Category:", sorted(products["category"].unique()))

customers["full_name"] = customers["full_name"].astype(str).str.strip().str.title()
customers["city"]      = customers["city"].astype(str).str.strip().str.title()
orders["unit_price"] = pd.to_numeric(
    orders["unit_price"].astype(str)
    .str.replace(",", "", regex=False)
    .str.replace("VND", "", regex=False)
    .str.strip(),
    errors="coerce",
)
orders["quantity"]        = pd.to_numeric(orders["quantity"],     errors="coerce")
orders["discount_pct"]    = pd.to_numeric(orders["discount_pct"], errors="coerce")
orders["order_timestamp"] = pd.to_datetime(orders["order_timestamp"], errors="coerce")
orders["status"]          = orders["status"].str.strip().str.upper()
orders["channel"]         = orders["channel"].str.strip().str.upper()

orders = ( orders.sort_values("order_timestamp", na_position = "first").drop_duplicates(subset = "order_id", keep = "last").reset_index(drop = True)    
          )

print(f"Sau dedup: {len(orders):,} ")
MAX_TS = pd.Timestamp("2026-12-31 23:59:59")
valid_cust = set(customers["customer_id"])
mask = (
    (orders["quantity"] > 0)
    & orders["discount_pct"].between(0.0, 1.0)
    & orders["unit_price"].notna()
    & orders["order_timestamp"].notna()
    & (orders["order_timestamp"] <= MAX_TS)
    & orders["customer_id"].isin(valid_cust)
    & ~orders["customer_id"].isin(blacklist)
)
clean = orders[mask].copy()
quarantine = orders[~mask].copy()
print(f"Hop le: {len(clean)} || Quarantine: {len(quarantine)}")
clean = clean.merge(products[["product_id", "category"]], how="left", on="product_id")
clean = clean.merge(
    customers[["customer_id", "city", "tier"]],
    on="customer_id", how="left",
)

clean["net_revenue"] = 0
paid_mask = clean["status"] == "PAID"
clean.loc[paid_mask, "net_revenue"] = (
    clean.loc[paid_mask, "quantity"]
    * clean.loc[paid_mask, "unit_price"]
    * (1 - clean.loc[paid_mask, "discount_pct"])
).round().astype("int64")

paid = clean[paid_mask].copy()
print(f"Don PAID: {len(paid):,}  |  Doanh thu thuan: {paid['net_revenue'].sum():,.0f} VND")
print(f"Phan 1 xong trong {(time.perf_counter() - t1) * 1000:.0f} ms")