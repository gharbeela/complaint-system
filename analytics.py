"""Dashboard numbers and Matplotlib charts (Pandas + Datetime)."""
from datetime import datetime, timedelta
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PERIOD_CODES = {"Daily": "D", "Weekly": "W", "Monthly": "M"}


def summary(df):
    if df.empty:
        return dict(total=0, pending=0, in_progress=0, resolved=0, rejected=0, unresolved=0, avg_days=0)
    resolved = df[df.status == "Resolved"]
    days = (resolved["resolved_at"] - resolved["created_at"]).dt.total_seconds() / 86400
    return dict(
        total=len(df),
        pending=int(df.status.isin(["Submitted", "Under Review"]).sum()),
        in_progress=int((df.status == "In Progress").sum()),
        resolved=len(resolved),
        rejected=int((df.status == "Rejected").sum()),
        unresolved=int((~df.status.isin(["Resolved", "Rejected"])).sum()),
        avg_days=round(days.mean(), 1) if len(days) else 0,
    )


def overdue(df, days=7):
    """Unresolved complaints older than `days`."""
    if df.empty:
        return df
    cutoff = datetime.now() - timedelta(days=days)
    out = df[~df.status.isin(["Resolved", "Rejected"]) & (df.created_at < cutoff)].copy()
    out["days_open"] = (datetime.now() - out["created_at"]).dt.days
    return out.sort_values("days_open", ascending=False)


def count_by(df, column):
    return df[column].fillna("Unassigned").value_counts()


def trend(df, period="Monthly"):
    code = PERIOD_CODES[period]
    s = df["created_at"].dt.to_period(code).value_counts().sort_index()
    s.index = s.index.astype(str)
    return s


def bar_chart(series, title, xlabel="", ylabel="Complaints"):
    fig, ax = plt.subplots(figsize=(6, 3.6))
    series.plot(kind="bar", ax=ax, color="#2E5C8A")
    ax.set_title(title); ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    return fig


def pie_chart(series, title):
    fig, ax = plt.subplots(figsize=(5, 3.6))
    ax.pie(series.values, labels=series.index, autopct="%1.0f%%", startangle=90)
    ax.set_title(title)
    fig.tight_layout()
    return fig


def line_chart(series, title):
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.plot(series.index, series.values, marker="o", color="#C0392B")
    ax.set_title(title); ax.set_ylabel("Complaints")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    return fig
