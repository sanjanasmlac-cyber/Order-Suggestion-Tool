import pandas as pd
import numpy as np
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

def process_data(df, months=3, abc_cutoffs="80,95"):
    df = df.copy()
    # find product column
    product_col = None
    for c in df.columns:
        if "product" in c.lower() and ("name" in c.lower() or "product"==c.lower()):
            product_col = c
            break
    if product_col is None:
        raise ValueError("Could not find product name column in the sheet.")
    # date col
    date_col = None
    for c in df.columns:
        if "date" in c.lower():
            date_col = c
            break
    if date_col is None:
        if "Year" in df.columns and "Month" in df.columns:
            df["Date"] = pd.to_datetime(df["Year"].astype(str)+"-"+df["Month"].astype(str)+"-01")
            date_col = "Date"
        else:
            raise ValueError("No date column found.")
    else:
        df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    # find sales and returns cols
    sales_col = None
    rtv_col = None
    for c in df.columns:
        if "sales qty" in c.lower() or ("sales" in c.lower() and "qty" in c.lower()):
            sales_col = c
        if "rtv qty" in c.lower() or ("return" in c.lower() and ("qty" in c.lower() or "rtv" in c.lower())):
            rtv_col = c
    if sales_col is None:
        for c in df.columns:
            if "sales value" in c.lower() or "sales net amount" in c.lower():
                sales_col = c
                break
    if rtv_col is None:
        rtv_col = None
    df["YearMonth"] = df[date_col].dt.to_period("M")
    if rtv_col:
        monthly = df.groupby([product_col, "YearMonth"]).agg(
            SalesQty = pd.NamedAgg(column=sales_col, aggfunc="sum"),
            RTVQty = pd.NamedAgg(column=rtv_col, aggfunc="sum"),
            SalesValue = pd.NamedAgg(column=sales_col, aggfunc="sum")
        ).reset_index()
    else:
        monthly = df.groupby([product_col, "YearMonth"]).agg(
            SalesQty = pd.NamedAgg(column=sales_col, aggfunc="sum"),
            RTVQty = pd.NamedAgg(column=sales_col, aggfunc=lambda x: 0),
            SalesValue = pd.NamedAgg(column=sales_col, aggfunc="sum")
        ).reset_index()
    monthly["YearMonth"] = monthly["YearMonth"].astype(str)
    agg = monthly.groupby(product_col).agg(
        TotalSales = ("SalesQty", "sum"),
        TotalReturns = ("RTVQty", "sum"),
        MonthsWithSales = ("SalesQty", lambda x: x.gt(0).sum()),
        AvgMonthlySales = ("SalesQty", lambda x: x.sum()/max(1, len(x))),
        MaxMonthSales = ("SalesQty", "max"),
        SalesValue = ("SalesValue", "sum")
    ).reset_index().rename(columns={product_col:"Product"})
    try:
        a_cut, b_cut = [float(x.strip()) for x in abc_cutoffs.split(",")]
    except:
        a_cut, b_cut = 80.0, 95.0
    agg = agg.sort_values("SalesValue", ascending=False)
    agg["CumPct"] = agg["SalesValue"].cumsum()/agg["SalesValue"].sum()*100
    def abc(x):
        if x<=a_cut: return "A"
        if x<=b_cut: return "B"
        return "C"
    agg["ABC"] = agg["CumPct"].apply(abc)
    return monthly, agg

def generate_suggestions(agg_df, months=3, lead_time_months=1.0, safety_stock_pct=20.0, returns_threshold_pct=30.0, min_order_qty=0):
    import numpy as np
    df = agg_df.copy()
    df["Avg Monthly Sales"] = df["AvgMonthlySales"]
    df["Max Month Sales"] = df["MaxMonthSales"]
    df["ReturnsPct"] = df["TotalReturns"]/(df["TotalSales"].replace(0, np.nan))*100
    df["ReturnsPct"] = df["ReturnsPct"].fillna(0)
    df["Suggested Order Qty"] = ((df["Avg Monthly Sales"] * lead_time_months)*(1 + safety_stock_pct/100.0)).round().astype(int)
    df["Suggested Order Qty"] = df["Suggested Order Qty"].apply(lambda x: max(x, min_order_qty))
    df["Reason"] = ""
    df.loc[df["ReturnsPct"]>returns_threshold_pct, "Suggested Order Qty"] = 0
    df.loc[df["ReturnsPct"]>returns_threshold_pct, "Reason"] = "High returns"
    df.loc[df["Avg Monthly Sales"]==0, "Reason"] = "No recent sales"
    df["ReorderFlag"] = df["Suggested Order Qty"]>0
    out_cols = ["Product","TotalSales","TotalReturns","ReturnsPct","Avg Monthly Sales","Max Month Sales","SalesValue","ABC","Suggested Order Qty","ReorderFlag","Reason"]
    for c in out_cols:
        if c not in df.columns:
            df[c]=0
    return df[out_cols]

def to_excel(df):
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Sheet1')
    return output.getvalue()


def make_pdf(df, title="Order Suggestions"):
    from io import BytesIO
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    c.setFont("Helvetica-Bold", 14)
    c.drawString(30, height-40, title)
    c.setFont("Helvetica", 9)
    y = height-70
    cols = df.columns.tolist()
    c.setFont("Helvetica-Bold", 9)
    x_positions = [30 + i*130 for i in range(min(5, len(cols)))]
    for i, col in enumerate(cols[:5]):
        c.drawString(x_positions[i], y, str(col))
    c.setFont("Helvetica", 8)
    y -= 15
    for idx in range(min(40, df.shape[0])):
        row = df.iloc[idx]
        for i, col in enumerate(cols[:5]):
            txt = str(row[col])
            c.drawString(x_positions[i], y, txt[:25])
        y -= 12
        if y < 50:
            c.showPage()
            y = height-50
    c.save()
    pdf = buffer.getvalue()
    buffer.close()
    return pdf