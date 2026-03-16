import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO
import re

st.set_page_config(page_title="AI Order Optimization System", layout="wide")

# ---------------- CUSTOM CORPORATE STYLING ----------------
st.markdown("""
<style>
.big-title {
    font-size:40px !important;
    font-weight:700;
    color:#1f2937;
}
.subtitle {
    font-size:18px;
    color:#4b5563;
}
.card {
    padding:20px;
    border-radius:15px;
    box-shadow:0px 4px 20px rgba(0,0,0,0.08);
    background-color:white;
    animation: fadeIn 1s ease-in;
}
@keyframes fadeIn {
    from {opacity:0; transform: translateY(15px);}
    to {opacity:1; transform: translateY(0);}
}
</style>
""", unsafe_allow_html=True)

# ---------------- SIDEBAR ----------------
st.sidebar.title("📊 Navigation")
page = st.sidebar.radio(
    "Go to",
    ["🏠 Home", "📂 Upload Data", "📈 Recommendations", "📊 Charts", "🤖 Chatbot", "⬇ Export"]
)

# ---------------- DATA PROCESSING FUNCTION ----------------
def process_data(df):

    df.columns = df.columns.str.strip()

    product_col = next(
        (c for c in df.columns if "product" in c.lower() or "sku" in c.lower()),
        df.columns[0]
    )

    qty_col = next(
        (c for c in df.columns if "sale" in c.lower() or "qty" in c.lower() or "quantity" in c.lower()),
        df.columns[1]
    )

    df[qty_col] = pd.to_numeric(df[qty_col], errors="coerce").fillna(0)

    agg = df.groupby(product_col)[qty_col].mean().reset_index()
    agg.columns = ["Product", "Average Sales"]

    agg["Suggested Order Qty"] = (agg["Average Sales"] * 1.2).round(0)

    mean_sales = agg["Average Sales"].mean()
    median_sales = agg["Average Sales"].median()

    def confidence(val):
        if val >= mean_sales:
            return "High"
        elif val >= median_sales:
            return "Medium"
        else:
            return "Low"

    agg["Confidence Level"] = agg["Average Sales"].apply(confidence)

    return agg


# ---------------- HOME ----------------
if page == "🏠 Home":

    st.markdown('<div class="big-title">🚀 AI Order Optimization System</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Corporate Inventory Intelligence Dashboard</div>', unsafe_allow_html=True)

    st.image("https://images.unsplash.com/photo-1460925895917-afdab827c52f", use_container_width=True)

    st.markdown("""
    ### 🔎 Features
    - Smart order quantity suggestions  
    - Confidence-based product insights  
    - Dynamic Top-N product intelligence  
    - AI-powered business chatbot  
    - Multi-format report export  
    """)

# ---------------- UPLOAD ----------------
elif page == "📂 Upload Data":

    st.header("📁 Upload Sales File")

    file = st.file_uploader("Upload Excel or CSV", type=["xlsx", "csv"])

    if file:
        if file.name.endswith(".csv"):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)

        st.session_state["data"] = df
        st.success("✅ File uploaded successfully")
        st.dataframe(df.head())

# ---------------- RECOMMENDATIONS ----------------
elif page == "📈 Recommendations":

    if "data" not in st.session_state:
        st.warning("⚠ Please upload data first.")
    else:
        agg = process_data(st.session_state["data"])

        st.header("📌 Product Recommendations")
        st.dataframe(agg)

        st.subheader("🔥 High Confidence Products")
        st.dataframe(agg[agg["Confidence Level"] == "High"])

# ---------------- CHARTS ----------------
elif page == "📊 Charts":

    if "data" not in st.session_state:
        st.warning("⚠ Please upload data first.")
    else:
        agg = process_data(st.session_state["data"])

        top_n = st.slider("Select Top N Products", 1, 20, 5)

        top_products = agg.sort_values(
            "Suggested Order Qty", ascending=False
        ).head(top_n)

        st.subheader("📊 Top Performing Products (Bar Chart)")
        fig_bar = px.bar(
            top_products,
            x="Product",
            y="Suggested Order Qty",
            color="Suggested Order Qty"
        )
        st.plotly_chart(fig_bar, use_container_width=True)

        st.subheader("📈 Confidence Distribution (Pie Chart)")
        conf = top_products["Confidence Level"].value_counts().reset_index()
        conf.columns = ["Confidence Level", "Count"]

        fig_pie = px.pie(conf, names="Confidence Level", values="Count")
        st.plotly_chart(fig_pie, use_container_width=True)

        st.subheader("🍩 Confidence Distribution (Donut Chart)")
        fig_donut = px.pie(conf, names="Confidence Level", values="Count", hole=0.5)
        st.plotly_chart(fig_donut, use_container_width=True)

# ---------------- CHATBOT ----------------
elif page == "🤖 Chatbot":

    st.header("🤖 Smart Business Assistant")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    if "last_result" not in st.session_state:
        st.session_state["last_result"] = None

    user_input = st.text_input("Ask about products, confidence, comparison, etc.")

    if st.button("Send") and user_input:

        question = user_input.lower()
        result_df = None

        if "data" not in st.session_state:
            response = "Please upload your sales data first."
        else:
            agg = process_data(st.session_state["data"])

            # Average Sales
            if "average sales" in question:
                response = f"Overall average sales is {round(agg['Average Sales'].mean(),2)} units."

            # Confidence Logic
            elif "confidence logic" in question:
                response = (
                    "Confidence is based on Mean and Median.\n"
                    "High: Sales >= Mean\n"
                    "Medium: Between Mean and Median\n"
                    "Low: Below Median."
                )

            # Medium Confidence
            elif "medium confidence" in question:
                result_df = agg[agg["Confidence Level"] == "Medium"]
                response = "Here are the Medium confidence products."

            # High Confidence
            elif "high confidence" in question:
                result_df = agg[agg["Confidence Level"] == "High"]
                response = "Here are the High confidence products."

            # Why Product High
            elif "why" in question:
                found = None
                for p in agg["Product"]:
                    if p.lower() in question:
                        found = p
                        break

                if found:
                    row = agg[agg["Product"] == found]
                    avg = row["Average Sales"].values[0]
                    mean_val = agg["Average Sales"].mean()
                    response = (
                        f"{found} is High because its average sales ({round(avg,2)}) "
                        f"is greater than overall mean ({round(mean_val,2)})."
                    )
                else:
                    response = "Please mention the exact product name."

            # Compare Products
            elif "compare" in question:
                products_found = []
                for p in agg["Product"]:
                    if p.lower() in question:
                        products_found.append(p)

                if len(products_found) >= 2:
                    result_df = agg[agg["Product"].isin(products_found[:2])]
                    response = f"Comparison between {products_found[0]} and {products_found[1]}:"
                else:
                    response = "Please mention two product names to compare."

            else:
                response = "Please ask a valid business-related question."

        st.session_state.chat_history.append(("You", user_input))
        st.session_state.chat_history.append(("AI", response))
        st.session_state["last_result"] = result_df

    for role, message in st.session_state.chat_history:
        if role == "You":
            st.markdown(f"**🧑 You:** {message}")
        else:
            st.markdown(f"**🤖 AI:** {message}")

    if st.session_state["last_result"] is not None:
        st.subheader("📋 Result Data")
        st.dataframe(st.session_state["last_result"])

# ---------------- EXPORT ----------------
elif page == "⬇ Export":

    if "data" not in st.session_state:
        st.warning("⚠ Please upload data first.")
    else:
        agg = process_data(st.session_state["data"])

        st.header("📥 Download Reports")

        csv = agg.to_csv(index=False).encode("utf-8")
        st.download_button("📄 Download as CSV", csv, "report.csv", "text/csv")

        buffer = BytesIO()
        agg.to_excel(buffer, index=False)
        buffer.seek(0)

        st.download_button(
            "📊 Download as Excel",
            buffer,
            "report.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )