import pandas as pd

# ---------------------------------------------
# Helper: find product inside the user's query
# ---------------------------------------------
def _find_product_match(query, products):
    q = query.lower()
    for prod in products:
        try:
            if isinstance(prod, str) and prod.lower() in q:
                return prod
        except:
            continue
    return None


# ---------------------------------------------
# Main chatbot function (simple rule-based bot)
# ---------------------------------------------
def answer_query(query: str, df: pd.DataFrame):
    """
    OrderBot 🤖 — A simple chatbot that answers questions 
    about product sales, returns, reorder suggestions and ABC category.
    
    Returns:
      (reply_text, optional_dataframe)
    """
    q = query.lower().strip()

    # 1️⃣ Check product-specific queries
    prod = _find_product_match(q, df["Product"].unique())
    if prod:
        row = df[df["Product"] == prod].iloc[0]
        txt = (
            f"📦 **Product:** {prod}\n"
            f"📊 **Total Sales:** {row.get('TotalSales', 0)}\n"
            f"↩️ **Total Returns:** {row.get('TotalReturns', 0)}\n"
            f"❗ **Returns %:** {row.get('ReturnsPct', 0):.1f}%\n"
            f"📅 **Avg Monthly Sales:** {row.get('Avg Monthly Sales', 0)}\n"
            f"🛒 **Suggested Order Qty:** {row.get('Suggested Order Qty', 0)}"
        )
        return txt, None

    # 2️⃣ Reorder suggestions
    if "reorder" in q or "re-order" in q:
        r = df[df["ReorderFlag"] == True].sort_values("Suggested Order Qty", ascending=False)

        if r.empty:
            return "✔️ No products currently need to be reordered.", None

        return f"🟢 **{len(r)} products need reorder. Showing top results:**", r

    # 3️⃣ Highest returns
    if "highest return" in q or "top returns" in q or "top 5 returns" in q:
        r = df.sort_values("ReturnsPct", ascending=False).head(10)
        return "🔝 **Top products with highest return percentage:**", r

    # 4️⃣ Highest sales
    if "highest sale" in q or "top sales" in q or "top 5 sales" in q:
        r = df.sort_values("SalesValue", ascending=False).head(10)
        return "💰 **Top selling products (by Sales Value):**", r

    # 5️⃣ ABC categories
    if "abc a" in q or "abc-a" in q or "category a" in q:
        r = df[df["ABC"] == "A"]
        return f"🅰️ **{len(r)} products are in ABC-A category:**", r

    if "abc b" in q or "abc-b" in q:
        r = df[df["ABC"] == "B"]
        return f"🅱️ **{len(r)} products are in ABC-B category:**", r

    if "abc c" in q or "abc-c" in q:
        r = df[df["ABC"] == "C"]
        return f"🇨 **{len(r)} products are in ABC-C category:**", r

    # 6️⃣ Total sales (overall)
    if "total sales" in q and "product" not in q:
        total = int(df["TotalSales"].sum())
        return f"📈 **Total Sales across all products: {total} units**", None

    # 7️⃣ Fall-back response
    return (
        "🤖 I didn't understand that.\n"
        "Try asking:\n"
        "- *Which products to reorder?*\n"
        "- *Top 5 returns*\n"
        "- *Top 5 sales*\n"
        "- *Show ABC A category*\n"
        "- *Ask about a specific product name*",
        None
    )