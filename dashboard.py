"""
MediCore Pre-Built Dashboard — 5 analytical panels using live DB data.
Run with: streamlit run dashboard.py
"""
import streamlit as st
import pandas as pd
import plotly.express as px
from src.database.connection import execute_query
from src.observability.langfuse_setup import langfuse_client

st.set_page_config(page_title="MediCore Dashboard", layout="wide", page_icon="🏥")
st.title(" MediCore Hospital Analytics Dashboard")
st.caption("Live data from MediCore Hospital CRM")

# ── Panel 1: Revenue Trend (Monthly) ────────────────────────────────────────
with st.container():
    st.subheader(" Monthly Revenue Trend")
    try:
        rows = execute_query("""
            SELECT DATE_TRUNC('month', invoice_date) AS month,
                   SUM(net_amount) AS total_revenue
            FROM billing_invoices
            WHERE status = 'Paid'
            GROUP BY 1 ORDER BY 1
        """)
        df = pd.DataFrame(rows)
        df["month"] = pd.to_datetime(df["month"])
        fig = px.line(df, x="month", y="total_revenue",
                      title="Monthly Revenue (Paid Invoices)",
                      labels={"month": "Month", "total_revenue": "Revenue (LKR)"},
                      markers=True)
        st.plotly_chart(fig, use_container_width=True)
        max_month = df.loc[df["total_revenue"].idxmax()]
        st.info(f"💡 Peak revenue was LKR {max_month['total_revenue']:,.0f} in {max_month['month'].strftime('%B %Y')}.")
    except Exception as e:
        st.error(f"Revenue panel error: {e}")

st.divider()

# ── Panel 2: Top 10 Diagnoses ───────────────────────────────────────────────
with st.container():
    st.subheader(" Top 10 Most Common Diagnoses")
    try:
        rows = execute_query("""
            SELECT diagnosis_description, COUNT(*) AS count
            FROM diagnoses
            GROUP BY diagnosis_description
            ORDER BY count DESC LIMIT 10
        """)
        df = pd.DataFrame(rows)
        fig = px.bar(df, x="count", y="diagnosis_description", orientation="h",
                     title="Top 10 Diagnoses by Frequency",
                     labels={"count": "Cases", "diagnosis_description": "Diagnosis"})
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
        top = df.iloc[0]
        st.info(f" The most frequent diagnosis is '{top['diagnosis_description']}' with {top['count']} recorded cases.")
    except Exception as e:
        st.error(f"Diagnoses panel error: {e}")

st.divider()

# ── Panel 3: Doctor Appointment Load ────────────────────────────────────────
with st.container():
    st.subheader("👨‍⚕️ Doctor Appointment Load (Top 15)")
    try:
        rows = execute_query("""
            SELECT CONCAT(d.first_name, ' ', d.last_name) AS doctor,
                   COUNT(a.appointment_id) AS appointments
            FROM doctors d
            JOIN appointments a ON d.doctor_id = a.doctor_id
            GROUP BY doctor ORDER BY appointments DESC LIMIT 15
        """)
        df = pd.DataFrame(rows)
        fig = px.bar(df, x="doctor", y="appointments",
                     title="Top 15 Doctors by Appointment Volume",
                     labels={"doctor": "Doctor", "appointments": "Appointments"})
        fig.update_xaxes(tickangle=45)
        st.plotly_chart(fig, use_container_width=True)
        st.info(f" The busiest doctor is {df.iloc[0]['doctor']} with {df.iloc[0]['appointments']} appointments.")
    except Exception as e:
        st.error(f"Doctor load panel error: {e}")

st.divider()

# ── Panel 4: Payment Method Breakdown ───────────────────────────────────────
with st.container():
    st.subheader(" Payment Method Distribution")
    try:
        rows = execute_query("""
            SELECT payment_method, COUNT(*) AS count, SUM(amount) AS total
            FROM payments
            GROUP BY payment_method ORDER BY total DESC
        """)
        df = pd.DataFrame(rows)
        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(df, names="payment_method", values="count",
                         title="Payment Count by Method")
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig = px.pie(df, names="payment_method", values="total",
                         title="Payment Value by Method")
            st.plotly_chart(fig, use_container_width=True)
        top_method = df.iloc[0]
        st.info(f" '{top_method['payment_method']}' is the most common payment method, "
                f"accounting for LKR {top_method['total']:,.0f} in total payments.")
    except Exception as e:
        st.error(f"Payment panel error: {e}")

st.divider()

# ── Panel 5: Monthly Admissions vs Discharges ───────────────────────────────
with st.container():
    st.subheader(" Monthly Admissions vs. Discharges")
    try:
        rows = execute_query("""
            SELECT DATE_TRUNC('month', admission_date) AS month,
                   COUNT(*) FILTER (WHERE status = 'Discharged') AS discharges,
                   COUNT(*) AS admissions
            FROM admissions
            GROUP BY 1 ORDER BY 1
        """)
        df = pd.DataFrame(rows)
        df["month"] = pd.to_datetime(df["month"])
        fig = px.line(df, x="month", y=["admissions", "discharges"],
                      title="Monthly Admissions vs. Discharges",
                      labels={"value": "Count", "variable": "Type", "month": "Month"},
                      markers=True)
        st.plotly_chart(fig, use_container_width=True)
        latest = df.iloc[-1]
        st.info(f" In the most recent month, there were {latest['admissions']} admissions "
                f"and {latest['discharges']} discharges.")
    except Exception as e:
        st.error(f"Admissions panel error: {e}")
