from html import escape
from io import BytesIO
from pathlib import Path
from textwrap import dedent

import pandas as pd
import streamlit as st

from configs import PROFILE_CONFIGS
from lead_quality_analyzer import analyze_row, ensure_columns


REQUIRED_COLUMNS = [
    "first_name",
    "last_name",
    "email",
    "company_name",
    "job_title",
    "country",
    "phone_number",
    "project_intent_flag",
    "project_description",
    "inquiry_type",
]

DEMO_FILES = {
    "construction": Path("demo_leads.csv"),
    "saas": Path("demo_leads_saas.csv"),
}

LOW_CONTEXT_PHRASES = [
    "no context",
    "no details",
    "no details provided",
    "just looking",
    "just looking for information",
    "looking at options",
    "need help",
    "help",
    "general inquiry",
    "test",
    "n/a",
    "",
]

ROUTE_DISPLAY = {
    "Sales": "Sales Ready",
    "BDR": "BDR Follow-Up",
    "Support / Technical / Customer Service": "Support Redirect",
    "No Sales Action": "Low / Fail",
    "Disqualify": "Low / Fail",
}

ROUTE_THEME = {
    "Sales Ready": "positive",
    "BDR Follow-Up": "info",
    "Future Follow-Up": "warn",
    "Support Redirect": "neutral",
    "Low / Fail": "danger",
}


def read_uploaded_file(uploaded_file) -> pd.DataFrame:
    file_bytes = uploaded_file.getvalue()
    file_obj = BytesIO(file_bytes)
    filename = uploaded_file.name.lower()

    if filename.endswith(".csv"):
        return pd.read_csv(file_obj)
    if filename.endswith(".xlsx"):
        return pd.read_excel(file_obj)

    raise ValueError("Unsupported file format. Please upload a CSV or XLSX file.")


def load_demo_data(profile: str) -> pd.DataFrame:
    demo_path = DEMO_FILES[profile]
    if not demo_path.exists():
        raise FileNotFoundError(f"Demo file not found: {demo_path}")
    return pd.read_csv(demo_path)


def score_leads(df: pd.DataFrame, profile: str) -> pd.DataFrame:
    config = PROFILE_CONFIGS[profile]
    prepared_df = ensure_columns(df.copy(), REQUIRED_COLUMNS)
    return prepared_df.apply(lambda row: analyze_row(row, config), axis=1)


def get_category_count(scored_df: pd.DataFrame, category: str) -> int:
    return int((scored_df["lead_category"] == category).sum())


def ordered_unique_columns(df: pd.DataFrame, preferred_columns: list[str]) -> list[str]:
    cols = []
    for col in preferred_columns:
        if col in df.columns and col not in cols:
            cols.append(col)
    for col in df.columns:
        if col not in cols:
            cols.append(col)
    return cols


def _text_wrap_columns(columns: list[str]) -> dict:
    return {col: st.column_config.TextColumn(width="large") for col in columns}


def _html_block(text: str) -> str:
    return dedent(text).strip()


def _inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        :root {
            --bg: #06101d;
            --bg-secondary: #091729;
            --panel: rgba(13, 24, 41, 0.94);
            --panel-strong: rgba(16, 29, 49, 0.98);
            --panel-soft: rgba(10, 19, 34, 0.9);
            --border: rgba(148, 163, 184, 0.16);
            --border-strong: rgba(148, 163, 184, 0.24);
            --text: #e8f0fb;
            --muted: #93a8c7;
            --teal: #2dd4bf;
            --blue: #60a5fa;
            --amber: #fbbf24;
            --rose: #fb7185;
            --slate: #94a3b8;
            --shadow: 0 18px 70px rgba(2, 8, 23, 0.34);
            --radius-xl: 28px;
            --radius-lg: 22px;
            --radius-md: 18px;
            --radius-sm: 14px;
            --pill: 999px;
            --space-1: 0.5rem;
            --space-2: 1rem;
            --space-3: 1.25rem;
            --space-4: 1.5rem;
            --space-5: 2rem;
        }

        [data-testid="stAppViewContainer"] {
            background:
                radial-gradient(circle at top left, rgba(37, 99, 235, 0.16), transparent 24%),
                radial-gradient(circle at top right, rgba(45, 212, 191, 0.08), transparent 22%),
                linear-gradient(180deg, #030712 0%, #07101d 42%, #091423 100%);
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #08111e 0%, #0b1728 100%);
            border-right: 1px solid rgba(148, 163, 184, 0.12);
        }

        [data-testid="stSidebar"] * {
            color: var(--text);
        }

        .main .block-container {
            max-width: 1180px;
            padding-top: 0.95rem;
            padding-bottom: 2rem;
            padding-left: 1.25rem;
            padding-right: 1.25rem;
        }

        .app-shell {
            display: flex;
            flex-direction: column;
            gap: 1.25rem;
        }

        .hero-card,
        .summary-card,
        .metric-card,
        .action-card,
        .command-card,
        .cta-card,
        .lead-card,
        .queue-item,
        .detail-card,
        .doc-card,
        .export-card,
        .empty-card,
        .footer-card,
        .sidebar-panel,
        .chart-card {
            background: linear-gradient(180deg, var(--panel) 0%, var(--panel-soft) 100%);
            border: 1px solid var(--border);
            border-radius: var(--radius-lg);
            box-shadow: var(--shadow);
        }

        .hero-card {
            padding: 0.9rem 1rem 0.85rem 1rem;
            margin-bottom: 0.7rem;
        }

        .eyebrow {
            display: inline-flex;
            align-items: center;
            padding: 0.36rem 0.72rem;
            border-radius: var(--pill);
            background: rgba(96, 165, 250, 0.1);
            border: 1px solid rgba(96, 165, 250, 0.18);
            color: #bfdbfe;
            font-size: 0.77rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }

        .hero-title {
            margin: 0;
            color: #f8fbff;
            font-size: clamp(1.35rem, 1.8vw, 1.85rem);
            font-weight: 800;
            line-height: 1.05;
            letter-spacing: -0.03em;
        }

        .hero-subtitle {
            color: #cddcf0;
            font-size: 0.87rem;
            line-height: 1.42;
            max-width: 620px;
        }

        .pill-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin-top: 0.35rem;
            align-items: center;
        }

        .feature-pill,
        .status-pill,
        .route-pill,
        .signal-pill {
            display: inline-flex;
            align-items: center;
            border-radius: var(--pill);
            font-size: 0.8rem;
            font-weight: 700;
            line-height: 1;
            white-space: nowrap;
        }

        .feature-pill,
        .status-pill {
            padding: 0.3rem 0.58rem;
            border: 1px solid var(--border);
            background: rgba(255, 255, 255, 0.04);
            color: #d9e8fb;
        }

        .header-row {
            display: flex;
            justify-content: space-between;
            gap: 0.9rem;
            align-items: center;
        }

        .header-meta {
            color: var(--muted);
            font-size: 0.8rem;
            line-height: 1.35;
            margin-top: 0.4rem;
        }

        .summary-card,
        .command-card,
        .cta-card,
        .doc-card,
        .export-card,
        .footer-card,
        .chart-card {
            padding: 1.15rem 1.25rem;
        }

        .summary-grid,
        .command-grid,
        .decision-grid {
            display: grid;
            grid-template-columns: minmax(0, 1.7fr) minmax(280px, 1fr);
            gap: 1rem;
            align-items: stretch;
        }

        .kpi-strip {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(148px, 1fr));
            gap: 0.8rem;
        }

        .command-strip {
            padding: 0.95rem 1rem;
            margin-bottom: 0.7rem;
        }

        .command-strip-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(126px, 1fr));
            gap: 0.7rem;
        }

        .command-chip {
            padding: 0.62rem 0.72rem;
            border-radius: 16px;
            border: 1px solid rgba(148, 163, 184, 0.1);
            background: rgba(255, 255, 255, 0.025);
        }

        .command-chip-label {
            color: #95b1d2;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.2rem;
        }

        .command-chip-value {
            color: #f8fbff;
            font-size: 1.18rem;
            font-weight: 780;
            line-height: 1.1;
        }

        .toolbar-row {
            display: flex;
            align-items: center;
            gap: 0.8rem;
            margin-bottom: 0.95rem;
        }

        .toolbar-note {
            color: var(--muted);
            font-size: 0.84rem;
            line-height: 1.35;
            padding-top: 0.2rem;
        }

        .section-spacer {
            height: 0.35rem;
        }

        .action-row {
            margin-top: 0.65rem;
        }

        .metric-card.compact {
            padding: 0.9rem 0.95rem;
        }

        .metric-card.compact .card-value {
            font-size: 1.5rem;
            margin-bottom: 0.35rem;
        }

        .metric-card.compact .card-copy {
            font-size: 0.84rem;
            line-height: 1.45;
        }

        .outcome-line {
            color: #f8fbff;
            font-size: 1.18rem;
            font-weight: 720;
            line-height: 1.4;
            margin: 0.55rem 0 0 0;
        }

        .decision-title {
            color: #f8fbff;
            font-size: 1.05rem;
            font-weight: 760;
            margin-bottom: 0.35rem;
        }

        .decision-copy {
            color: #d6e2f2;
            font-size: 0.92rem;
            line-height: 1.55;
        }

        .decision-note {
            margin-top: 0.8rem;
            padding-top: 0.8rem;
            border-top: 1px solid rgba(148, 163, 184, 0.12);
        }

        .cta-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.75rem;
        }

        .cta-tile {
            padding: 0.85rem 0.95rem;
            border-radius: var(--radius-md);
            border: 1px solid rgba(148, 163, 184, 0.16);
            background: rgba(255, 255, 255, 0.03);
        }

        .cta-tile-title {
            color: #f8fbff;
            font-size: 0.88rem;
            font-weight: 720;
            margin-bottom: 0.22rem;
        }

        .cta-tile-copy {
            color: var(--muted);
            font-size: 0.82rem;
            line-height: 1.45;
        }

        .summary-title,
        .section-title {
            color: #f8fbff;
            font-size: 1.26rem;
            font-weight: 780;
            margin: 0;
        }

        .summary-copy,
        .section-copy,
        .doc-copy,
        .muted-text {
            color: var(--muted);
            line-height: 1.6;
            font-size: 0.95rem;
        }

        .operator-actions {
            display: grid;
            gap: 0.75rem;
        }

        .operator-action {
            padding: 0.9rem 1rem;
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: rgba(255, 255, 255, 0.03);
        }

        .operator-action strong {
            color: #f8fbff;
        }

        .grid {
            display: grid;
            gap: 1rem;
        }

        .metric-grid {
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
        }

        .action-grid {
            grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
        }

        .metric-card,
        .action-card,
        .lead-card,
        .empty-card {
            padding: 1rem;
            min-height: 100%;
        }

        .section-kicker,
        .card-label {
            color: #95b1d2;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }

        .card-label {
            margin-bottom: 0.55rem;
        }

        .card-value {
            color: #f8fbff;
            font-size: 1.9rem;
            font-weight: 800;
            line-height: 1;
            margin-bottom: 0.55rem;
        }

        .card-copy {
            color: var(--muted);
            font-size: 0.9rem;
            line-height: 1.5;
        }

        .status-pill {
            margin-top: 0.8rem;
        }

        .status-pill.positive,
        .route-pill.positive,
        .signal-pill.positive {
            color: #c6fff3;
            background: rgba(45, 212, 191, 0.14);
            border: 1px solid rgba(45, 212, 191, 0.24);
        }

        .status-pill.info,
        .route-pill.info,
        .signal-pill.info {
            color: #d8e9ff;
            background: rgba(96, 165, 250, 0.14);
            border: 1px solid rgba(96, 165, 250, 0.24);
        }

        .status-pill.warn,
        .route-pill.warn,
        .signal-pill.warn {
            color: #ffedc1;
            background: rgba(251, 191, 36, 0.14);
            border: 1px solid rgba(251, 191, 36, 0.24);
        }

        .status-pill.neutral,
        .route-pill.neutral,
        .signal-pill.neutral {
            color: #e2e8f0;
            background: rgba(148, 163, 184, 0.12);
            border: 1px solid rgba(148, 163, 184, 0.2);
        }

        .status-pill.danger,
        .route-pill.danger,
        .signal-pill.danger {
            color: #ffd5dd;
            background: rgba(251, 113, 133, 0.14);
            border: 1px solid rgba(251, 113, 133, 0.24);
        }

        .lead-card,
        .queue-item {
            display: flex;
            flex-direction: column;
            gap: 0.35rem;
        }

        .lead-top,
        .queue-top {
            display: flex;
            justify-content: space-between;
            gap: 0.8rem;
            align-items: flex-start;
        }

        .queue-list {
            display: flex;
            flex-direction: column;
            gap: 0.55rem;
        }

        .queue-item {
            padding: 0.72rem 0.85rem;
        }

        .queue-item.warn {
            border-color: rgba(251, 191, 36, 0.22);
        }

        .queue-item.positive {
            border-color: rgba(45, 212, 191, 0.22);
        }

        .queue-item.selected {
            border-color: rgba(96, 165, 250, 0.26);
            background: linear-gradient(180deg, rgba(17, 31, 53, 0.98) 0%, rgba(12, 25, 43, 0.96) 100%);
            box-shadow: 0 14px 46px rgba(2, 8, 23, 0.3);
        }

        .queue-rank {
            min-width: 2.15rem;
            height: 2.15rem;
            border-radius: 0.75rem;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.88rem;
            font-weight: 800;
            color: #f8fbff;
            background: rgba(96, 165, 250, 0.14);
            border: 1px solid rgba(96, 165, 250, 0.2);
        }

        .queue-rank.warn {
            background: rgba(251, 191, 36, 0.12);
            border-color: rgba(251, 191, 36, 0.18);
        }

        .queue-rank.positive {
            background: rgba(45, 212, 191, 0.12);
            border-color: rgba(45, 212, 191, 0.18);
        }

        .queue-main {
            display: grid;
            grid-template-columns: 2.2rem minmax(0, 1fr) auto;
            gap: 0.75rem;
            align-items: start;
        }

        .queue-heading {
            display: flex;
            flex-wrap: wrap;
            gap: 0.35rem;
            align-items: baseline;
        }

        .queue-inline {
            color: #dbe8f8;
            font-size: 0.84rem;
            line-height: 1.38;
            margin-top: 0.18rem;
        }

        .queue-inline-label {
            color: #aac0db;
            font-weight: 700;
            margin-right: 0.25rem;
        }

        .queue-inline.next {
            color: #c4d5eb;
        }

        .lead-name {
            color: #f8fbff;
            font-size: 0.96rem;
            font-weight: 760;
            line-height: 1.15;
        }

        .lead-company {
            color: #cfddf0;
            font-size: 0.88rem;
        }

        .lead-meta {
            color: var(--muted);
            font-size: 0.8rem;
            line-height: 1.3;
            margin-top: 0.1rem;
        }

        .lead-badges {
            display: flex;
            flex-wrap: wrap;
            justify-content: flex-end;
            gap: 0.35rem;
        }

        .route-pill,
        .signal-pill {
            padding: 0.28rem 0.52rem;
            font-size: 0.74rem;
        }

        .lead-contact {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
        }

        .contact-chip {
            color: #cbd9ec;
            font-size: 0.8rem;
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-radius: var(--pill);
            padding: 0.32rem 0.58rem;
            background: rgba(255, 255, 255, 0.03);
        }

        .queue-header {
            display: flex;
            justify-content: space-between;
            gap: 1rem;
            align-items: center;
            margin-bottom: 0.65rem;
        }

        .queue-count {
            color: #f8fbff;
            font-size: 0.88rem;
            font-weight: 700;
        }

        .workbench-grid {
            display: grid;
            grid-template-columns: minmax(320px, 0.95fr) minmax(0, 1.15fr);
            gap: 1rem;
            align-items: start;
        }

        .panel-card {
            padding: 1rem 1.05rem;
        }

        .panel-title {
            color: #f8fbff;
            font-size: 1rem;
            font-weight: 760;
            margin-bottom: 0.2rem;
        }

        .panel-copy {
            color: var(--muted);
            font-size: 0.87rem;
            line-height: 1.45;
            margin-bottom: 0.8rem;
        }

        .brief-card {
            padding: 1rem 1.1rem;
        }

        .brief-header {
            display: flex;
            justify-content: space-between;
            gap: 0.9rem;
            align-items: start;
        }

        .brief-kicker {
            color: #95b1d2;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.28rem;
        }

        .brief-title {
            color: #f8fbff;
            font-size: 1.18rem;
            font-weight: 780;
            line-height: 1.15;
            margin: 0;
        }

        .brief-subtitle {
            color: #d1deef;
            font-size: 0.92rem;
            margin-top: 0.22rem;
        }

        .brief-meta {
            color: var(--muted);
            font-size: 0.84rem;
            margin-top: 0.18rem;
        }

        .brief-section {
            margin-top: 0.9rem;
            padding-top: 0.9rem;
            border-top: 1px solid rgba(148, 163, 184, 0.12);
        }

        .brief-section-title {
            color: #f8fbff;
            font-size: 0.78rem;
            font-weight: 720;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 0.34rem;
        }

        .brief-copy {
            color: #d9e6f7;
            font-size: 0.92rem;
            line-height: 1.55;
        }

        .contact-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.7rem;
        }

        .contact-card {
            padding: 0.75rem 0.8rem;
            border-radius: 14px;
            border: 1px solid rgba(148, 163, 184, 0.12);
            background: rgba(255, 255, 255, 0.03);
        }

        .contact-label {
            color: #95b1d2;
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 0.22rem;
        }

        .contact-value {
            color: #f1f5f9;
            font-size: 0.9rem;
            line-height: 1.4;
        }

        .chart-card {
            display: flex;
            flex-direction: column;
            gap: 0.9rem;
        }

        .bar-stack {
            display: flex;
            flex-direction: column;
            gap: 0.78rem;
        }

        .bar-row {
            display: grid;
            grid-template-columns: 170px minmax(0, 1fr) 54px;
            gap: 0.85rem;
            align-items: center;
        }

        .bar-label {
            color: #dce8f9;
            font-size: 0.9rem;
            font-weight: 650;
        }

        .bar-rail {
            height: 11px;
            border-radius: var(--pill);
            background: rgba(148, 163, 184, 0.12);
            overflow: hidden;
        }

        .bar-fill {
            height: 100%;
            border-radius: var(--pill);
        }

        .bar-fill.positive { background: linear-gradient(90deg, #2dd4bf, #14b8a6); }
        .bar-fill.info { background: linear-gradient(90deg, #60a5fa, #3b82f6); }
        .bar-fill.warn { background: linear-gradient(90deg, #fbbf24, #f59e0b); }
        .bar-fill.neutral { background: linear-gradient(90deg, #94a3b8, #64748b); }
        .bar-fill.danger { background: linear-gradient(90deg, #fb7185, #e11d48); }

        .bar-value {
            color: #f8fbff;
            font-size: 0.9rem;
            font-weight: 700;
            text-align: right;
        }

        .doc-card {
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .detail-card {
            padding: 0.75rem 0.85rem;
        }

        .detail-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.75rem;
        }

        .detail-label {
            color: #95b1d2;
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 0.18rem;
        }

        .detail-copy {
            color: #dbe8f8;
            font-size: 0.89rem;
            line-height: 1.5;
        }

        .doc-section {
            padding-top: 0.95rem;
            border-top: 1px solid rgba(148, 163, 184, 0.12);
        }

        .doc-section:first-child {
            padding-top: 0;
            border-top: none;
        }

        .doc-heading {
            color: #f8fbff;
            font-size: 0.98rem;
            font-weight: 760;
            margin-bottom: 0.45rem;
        }

        .doc-list {
            display: flex;
            flex-direction: column;
            gap: 0.72rem;
        }

        .doc-item {
            padding: 0.8rem 0.9rem;
            border-radius: var(--radius-md);
            border: 1px solid rgba(148, 163, 184, 0.12);
            background: rgba(255, 255, 255, 0.03);
        }

        .doc-item-title {
            color: #f8fbff;
            font-size: 0.92rem;
            font-weight: 720;
            margin-bottom: 0.28rem;
        }

        .doc-item-meta {
            color: #a8bad4;
            font-size: 0.83rem;
            margin-bottom: 0.34rem;
        }

        .empty-card {
            padding: 1rem 1.05rem;
            border-style: dashed;
        }

        .section-block {
            display: flex;
            flex-direction: column;
            gap: 0.9rem;
        }

        .section-header {
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
        }

        .sidebar-title {
            color: #f8fbff;
            font-size: 0.92rem;
            font-weight: 760;
            margin-bottom: 0.45rem;
            letter-spacing: 0.02em;
        }

        .sidebar-caption {
            color: var(--muted);
            font-size: 0.83rem;
            line-height: 1.45;
            margin-bottom: 0.8rem;
        }

        [data-testid="stSidebar"] [data-baseweb="input"] input,
        [data-testid="stSidebar"] [data-baseweb="select"] div,
        [data-testid="stSidebar"] [data-baseweb="input"] {
            background: rgba(255, 255, 255, 0.04);
            border-color: rgba(148, 163, 184, 0.16);
        }

        .stButton > button,
        .stDownloadButton > button {
            border-radius: 14px;
            border: 1px solid rgba(45, 212, 191, 0.26);
            background: linear-gradient(135deg, rgba(45, 212, 191, 0.16), rgba(96, 165, 250, 0.18));
            color: #f8fbff;
            font-weight: 720;
            min-height: 2.35rem;
            padding-top: 0.35rem;
            padding-bottom: 0.35rem;
        }

        div[data-testid="stExpander"] {
            border: 1px solid rgba(148, 163, 184, 0.14);
            border-radius: 16px;
            background: rgba(11, 21, 36, 0.68);
        }

        div[data-testid="stExpander"] details summary {
            padding-top: 0.15rem;
            padding-bottom: 0.15rem;
        }

        div[data-testid="stExpander"] details summary p {
            font-size: 0.84rem;
        }

        div[data-testid="stDataFrame"] {
            border: 1px solid rgba(148, 163, 184, 0.14);
            border-radius: 16px;
            overflow: hidden;
        }

        button[kind="secondary"][data-baseweb="tab"] {
            border-radius: var(--pill);
            color: #d2def0;
            background: rgba(255, 255, 255, 0.03);
            padding-left: 0.9rem;
            padding-right: 0.9rem;
        }

        button[kind="secondary"][data-baseweb="tab"][aria-selected="true"] {
            background: rgba(96, 165, 250, 0.16);
            color: #f8fbff;
        }

        div[data-baseweb="tab-list"] {
            gap: 0.35rem;
            margin-bottom: 0.75rem;
        }

        .footer-card {
            padding: 0.95rem 1.15rem;
        }

        @media (max-width: 1024px) {
            .summary-grid,
            .command-grid,
            .decision-grid,
            .detail-grid,
            .cta-grid,
            .workbench-grid,
            .contact-grid {
                grid-template-columns: 1fr;
            }
        }

        @media (max-width: 768px) {
            .main .block-container {
                padding-left: 0.95rem;
                padding-right: 0.95rem;
            }

            .hero-card,
            .summary-card,
            .chart-card,
            .doc-card,
            .export-card {
                padding: 1rem;
            }

            .queue-main {
                grid-template-columns: 1fr;
                gap: 0.7rem;
            }

            .bar-row {
                grid-template-columns: 1fr;
                gap: 0.35rem;
            }

            .bar-value {
                text-align: left;
            }

            .lead-top {
                flex-direction: column;
            }

            .lead-badges {
                justify-content: flex-start;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _safe_text(value) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def _format_value(value) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    if isinstance(value, float) and value.is_integer():
        return f"{value:.0f}"
    if isinstance(value, (int, float)):
        return f"{value}"
    return str(value)


def _short_text(text: str, limit: int = 120) -> str:
    cleaned = " ".join(_safe_text(text).split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip(" ,;:.") + "..."


def _lead_display_name(row: pd.Series) -> str:
    first = _safe_text(row.get("first_name"))
    last = _safe_text(row.get("last_name"))
    full_name = f"{first} {last}".strip()
    if full_name:
        return full_name
    email = _safe_text(row.get("email"))
    if email:
        return email
    return "Unknown Lead"


def _normalize_phrase_text(text: str) -> str:
    cleaned = " ".join(_safe_text(text).replace(";", " ").split())
    return cleaned.strip(" .")


def _build_call_why(project_description: str, inquiry_type: str) -> str:
    description = _normalize_phrase_text(project_description)
    inquiry = _normalize_phrase_text(inquiry_type).lower()
    description_lower = description.lower()

    if description:
        why = description
    elif inquiry:
        why = inquiry_type.strip()
    else:
        return "No project details provided."

    if inquiry == "quote request" or "quote request" in inquiry:
        if "requested pricing/quote support" not in why.lower():
            why = f"{why}; requested pricing/quote support"
    elif inquiry == "consultation" or "consultation" in inquiry:
        if any(term in description_lower for term in ("spec", "spec review", "review", "technical")):
            if "needs spec or technical review" not in why.lower():
                why = f"{why}; needs spec or technical review"
    elif inquiry:
        if inquiry not in description_lower:
            why = f"{why}; inquiry type: {inquiry_type.strip()}"

    if len(why) > 180:
        why = why[:177].rstrip(" ;") + "..."
    return why


def _build_call_angle(project_description: str, inquiry_type: str) -> str:
    inquiry = _normalize_phrase_text(inquiry_type).lower()
    description = _normalize_phrase_text(project_description).lower()
    text = f"{inquiry} {description}"

    if "quote request" in inquiry or "quote" in text or "pricing" in description:
        return "Open with project scope, timeline, and pricing needs."
    if "consultation" in inquiry or any(term in text for term in ("spec", "review", "technical")):
        return "Open with spec requirements, system details, and next decision step."
    if any(term in text for term in ("urgent", "active job", "active project", "emergency", "needs started", "need started")):
        return "Open with urgency, material needs, and timeline."
    if any(term in text for term in ("future", "planning", "planning stage", "budgeting", "later")):
        return "Open with discovery around scope, timeline, and decision process."
    return "Open with scope, timeline, and next steps."


def _theme_for_route(label: str) -> str:
    return ROUTE_THEME.get(label, "neutral")


def _display_route(recommended_route: str) -> str:
    return ROUTE_DISPLAY.get(recommended_route, recommended_route or "Unassigned")


def _operator_path(row: pd.Series) -> str:
    timing = _safe_text(row.get("opportunity_timing"))
    category = _safe_text(row.get("lead_category"))
    route = _safe_text(row.get("recommended_route"))

    if timing == "Immediate":
        return "Sales Ready"
    if timing == "Future":
        return "Future Follow-Up"
    if category == "Medium / BDR Pre-Qualify" or route == "BDR":
        return "BDR Follow-Up"
    if category == "Support Redirect" or route == "Support / Technical / Customer Service":
        return "Support Redirect"
    return "Low / Fail"


def _score_signal(row: pd.Series) -> str:
    score_breakdown = _safe_text(row.get("score_breakdown"))
    if score_breakdown:
        score_breakdown = score_breakdown.replace("|", " | ")
        return score_breakdown[:120] + ("..." if len(score_breakdown) > 120 else "")
    reasoning = _safe_text(row.get("reasoning"))
    if reasoning:
        return reasoning[:120] + ("..." if len(reasoning) > 120 else "")
    return "Scoring rationale available in the full worklist."


def _render_section_header(title: str, copy: str, kicker: str) -> None:
    st.markdown(
        _html_block(
            f"""
        <div class="section-header">
            <div class="section-kicker">{escape(kicker)}</div>
            <div class="section-title">{escape(title)}</div>
            <div class="section-copy">{escape(copy)}</div>
        </div>
        """
        ),
        unsafe_allow_html=True,
    )


def _render_empty_card(title: str, copy: str) -> None:
    st.markdown(
        _html_block(
            f"""
        <div class="empty-card">
            <div class="card-label">{escape(title)}</div>
            <div class="card-copy">{escape(copy)}</div>
        </div>
        """
        ),
        unsafe_allow_html=True,
    )


def _render_page_header(source_label: str, using_demo_data: bool) -> None:
    status = "Demo data active" if using_demo_data else "Uploaded batch ready"
    status_theme = "warn" if using_demo_data else "positive"
    st.markdown(
        _html_block(
            f"""
        <div class="hero-card">
            <div class="header-row">
                <div>
                    <div class="hero-title">BDR Lead Prioritization Engine</div>
                    <div class="hero-subtitle">Open directly into the ranked call queue, follow-up path, and handoff artifacts for this batch.</div>
                </div>
                <div class="status-pill {status_theme}">{escape(status)}</div>
            </div>
            <div class="header-meta">{escape(source_label.replace('`', ''))}</div>
        </div>
        """
        ),
        unsafe_allow_html=True,
    )


def _generate_call_plan_state(scored_df: pd.DataFrame) -> None:
    st.session_state["call_plan_structured"] = _call_plan_sections(scored_df)
    st.session_state["call_plan_text"] = generate_call_report(scored_df)


def _lead_selector_label(row: pd.Series, rank: int) -> str:
    name = _lead_display_name(row)
    company = _safe_text(row.get("company_name")) or "Unknown Company"
    return f"#{rank} {name} - {company}"


def render_command_center(
    scored_df: pd.DataFrame,
    total_leads: int,
    immediate_count: int,
    future_count: int,
    routed_away_count: int,
    estimated_pipeline_value: float,
    estimated_bdr_hours_recovered: float,
    csv_bytes: bytes,
    profile: str,
) -> None:
    st.markdown(
        _html_block(
            f"""
        <div class="summary-card command-strip">
            <div class="command-strip-grid">
                <div class="command-chip">
                    <div class="command-chip-label">Leads analyzed</div>
                    <div class="command-chip-value">{total_leads:,}</div>
                </div>
                <div class="command-chip">
                    <div class="command-chip-label">Call now</div>
                    <div class="command-chip-value">{immediate_count:,}</div>
                </div>
                <div class="command-chip">
                    <div class="command-chip-label">Follow-up</div>
                    <div class="command-chip-value">{future_count:,}</div>
                </div>
                <div class="command-chip">
                    <div class="command-chip-label">Routed away</div>
                    <div class="command-chip-value">{routed_away_count:,}</div>
                </div>
                <div class="command-chip">
                    <div class="command-chip-label">Estimated pipeline</div>
                    <div class="command-chip-value">${estimated_pipeline_value:,.0f}</div>
                </div>
                <div class="command-chip">
                    <div class="command-chip-label">Time recovered</div>
                    <div class="command-chip-value">{estimated_bdr_hours_recovered:.1f} hrs</div>
                </div>
            </div>
        </div>
        """
        ),
        unsafe_allow_html=True,
    )

    toolbar_cols = st.columns([0.22, 0.2, 0.58], vertical_alignment="center")
    with toolbar_cols[0]:
        if st.button("Generate Call Plan", use_container_width=True, key="cta_generate_call_plan"):
            _generate_call_plan_state(scored_df)
    with toolbar_cols[1]:
        st.download_button(
            label="Export Scored CSV",
            data=csv_bytes,
            file_name=f"scored_leads_{profile}.csv",
            mime="text/csv",
            use_container_width=True,
            key="cta_export_scored_csv",
        )
    with toolbar_cols[2]:
        st.markdown(
            '<div class="toolbar-note">Call Now is the default workflow. Start with the highest-ranked lead brief below.</div>',
            unsafe_allow_html=True,
        )


def render_kpi_grid(kpis: list[dict]) -> None:
    html = ['<div class="kpi-strip">']
    for item in kpis:
        pill_html = ""
        if item.get("pill"):
            pill_html = (
                f'<div class="status-pill {escape(item.get("theme", "neutral"))}">'
                f"{escape(item['pill'])}</div>"
            )
        html.append(
            _html_block(
                f"""
            <div class="metric-card compact">
                <div class="card-label">{escape(item['label'])}</div>
                <div class="card-value">{escape(item['value'])}</div>
                <div class="card-copy">{escape(item['copy'])}</div>
                {pill_html}
            </div>
            """
            )
        )
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def render_lead_card(row: pd.Series, rank: int, theme: str, selected: bool = False) -> str:
    name = _lead_display_name(row)
    company = _safe_text(row.get("company_name")) or "Unknown Company"
    title = _safe_text(row.get("job_title")) or "Role not provided"
    score = _format_value(row.get("lead_score"))
    route_label = _display_route(_safe_text(row.get("recommended_route")))
    route_theme = _theme_for_route(route_label)
    why = _short_text(
        _build_call_why(_safe_text(row.get("project_description")), _safe_text(row.get("inquiry_type"))),
        limit=110,
    )
    next_step = _short_text(_safe_text(row.get("next_step")) or "No next step provided.", limit=105)

    selected_class = " selected" if selected else ""

    return _html_block(
        f"""
        <div class="queue-item {escape(theme)}{selected_class}">
            <div class="queue-main">
                <div class="queue-rank {escape(theme)}">#{rank}</div>
                <div>
                    <div class="queue-heading">
                        <div class="lead-name">{escape(name)}</div>
                        <div class="lead-company">{escape(company)}</div>
                    </div>
                    <div class="lead-meta">{escape(title)}</div>
                    <div class="queue-inline"><span class="queue-inline-label">Why:</span>{escape(why)}</div>
                    <div class="queue-inline next"><span class="queue-inline-label">Next:</span>{escape(next_step)}</div>
                </div>
                <div class="lead-badges">
                    <div class="signal-pill info">Score {escape(score)}</div>
                    <div class="route-pill {escape(route_theme)}">{escape(route_label)}</div>
                </div>
            </div>
        </div>
    """
    )


def _render_lead_brief(row: pd.Series) -> None:
    name = _lead_display_name(row)
    company = _safe_text(row.get("company_name")) or "Unknown Company"
    title = _safe_text(row.get("job_title")) or "Role not provided"
    score = _format_value(row.get("lead_score"))
    route_label = _display_route(_safe_text(row.get("recommended_route")))
    route_theme = _theme_for_route(route_label)
    email = _safe_text(row.get("email")) or "Not provided"
    phone = _safe_text(row.get("phone_number")) or "Not provided"
    project_description = _safe_text(row.get("project_description")) or "No project description provided."
    why = _build_call_why(_safe_text(row.get("project_description")), _safe_text(row.get("inquiry_type")))
    next_step = _safe_text(row.get("next_step")) or "No next step provided."
    reasoning = _safe_text(row.get("reasoning")) or "No audit rationale captured."
    score_breakdown = _safe_text(row.get("score_breakdown")) or "No scoring breakdown captured."

    st.markdown(
        _html_block(
            f"""
        <div class="doc-card brief-card">
            <div class="brief-header">
                <div>
                    <div class="brief-kicker">Selected Lead</div>
                    <div class="brief-title">{escape(name)}</div>
                    <div class="brief-subtitle">{escape(company)}</div>
                    <div class="brief-meta">{escape(title)}</div>
                </div>
                <div class="lead-badges">
                    <div class="signal-pill info">Score {escape(score)}</div>
                    <div class="route-pill {escape(route_theme)}">{escape(route_label)}</div>
                </div>
            </div>
            <div class="brief-section">
                <div class="brief-section-title">Contact</div>
                <div class="contact-grid">
                    <div class="contact-card">
                        <div class="contact-label">Email</div>
                        <div class="contact-value">{escape(email)}</div>
                    </div>
                    <div class="contact-card">
                        <div class="contact-label">Phone</div>
                        <div class="contact-value">{escape(phone)}</div>
                    </div>
                </div>
            </div>
            <div class="brief-section">
                <div class="brief-section-title">Project Context</div>
                <div class="brief-copy">{escape(project_description)}</div>
            </div>
            <div class="brief-section">
                <div class="brief-section-title">Why This Lead Matters</div>
                <div class="brief-copy">{escape(why)}</div>
            </div>
            <div class="brief-section">
                <div class="brief-section-title">Recommended Next Action</div>
                <div class="brief-copy">{escape(next_step)}</div>
            </div>
        </div>
        """
        ),
        unsafe_allow_html=True,
    )

    with st.expander("Audit rationale", expanded=False):
        st.write(reasoning)

    with st.expander("Scoring breakdown", expanded=False):
        st.write(score_breakdown)


def render_lead_queue(
    title: str,
    copy: str,
    df: pd.DataFrame,
    empty_message: str,
    expander_label: str,
    theme: str,
    key_prefix: str,
) -> None:
    if df.empty:
        _render_empty_card("Queue is clear", empty_message)
        return

    shortlist = df.head(5).reset_index(drop=True)
    options = list(range(1, len(shortlist) + 1))

    workbench_left, workbench_right = st.columns([0.95, 1.15], gap="large")

    with workbench_left:
        st.markdown(
            _html_block(
                f"""
            <div class="summary-card panel-card">
                <div class="panel-title">{escape(title)}</div>
                <div class="panel-copy">{escape(copy)}</div>
            </div>
            """
            ),
            unsafe_allow_html=True,
        )
        selected_rank = st.selectbox(
            "Focus lead",
            options=options,
            index=0,
            format_func=lambda rank: _lead_selector_label(shortlist.iloc[rank - 1], rank),
            key=f"{key_prefix}_selected_rank",
            label_visibility="collapsed",
        )
        st.markdown(
            _html_block(
                """
            <div class="queue-header">
                <div class="queue-count">Top ranked queue</div>
                <div class="muted-text">The selected lead is highlighted below.</div>
            </div>
            """
            ),
            unsafe_allow_html=True,
        )
        st.markdown('<div class="queue-list">', unsafe_allow_html=True)
        for rank, (_, row) in enumerate(shortlist.iterrows(), start=1):
            st.markdown(
                render_lead_card(row, rank, theme, selected=(rank == selected_rank)),
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    with workbench_right:
        _render_lead_brief(shortlist.iloc[selected_rank - 1])

    with st.expander(expander_label):
        _render_queue_table(df)


def _render_queue_table(df: pd.DataFrame) -> None:
    columns = [
        "first_name",
        "last_name",
        "company_name",
        "job_title",
        "lead_score",
        "recommended_route",
        "next_step",
        "project_description",
    ]
    if df.empty:
        st.caption("No rows available.")
        return

    display_columns = [col for col in columns if col in df.columns]
    st.dataframe(
        df[display_columns],
        use_container_width=True,
        hide_index=True,
        row_height=66,
        column_config={
            **_text_wrap_columns(
                [col for col in ["company_name", "job_title", "next_step", "project_description"] if col in display_columns]
            ),
            "lead_score": st.column_config.NumberColumn("lead_score", format="%.0f"),
        },
    )


def render_routing_overview(scored_df: pd.DataFrame) -> None:
    _render_section_header(
        "Routing Overview",
        "See how the batch breaks into clean operator paths without relying on a default chart widget.",
        "Distribution",
    )
    path_counts = (
        scored_df.assign(operator_path=scored_df.apply(_operator_path, axis=1))["operator_path"]
        .value_counts()
        .reindex(
            ["Sales Ready", "Future Follow-Up", "BDR Follow-Up", "Support Redirect", "Low / Fail"],
            fill_value=0,
        )
    )
    max_count = int(path_counts.max()) if len(path_counts) else 0
    bar_rows = []
    for label, count in path_counts.items():
        width = 0 if max_count == 0 else max(8, int((count / max_count) * 100))
        theme = _theme_for_route(label)
        bar_rows.append(
            _html_block(
                f"""
            <div class="bar-row">
                <div class="bar-label">{escape(label)}</div>
                <div class="bar-rail"><div class="bar-fill {escape(theme)}" style="width:{width}%"></div></div>
                <div class="bar-value">{count:,}</div>
            </div>
            """
            )
        )

    st.markdown(
        _html_block(
            f"""
        <div class="chart-card">
            <div class="muted-text">Action-path view for the batch. This keeps labels readable and avoids chart chrome.</div>
            <div class="bar-stack">
                {''.join(bar_rows)}
            </div>
        </div>
        """
        ),
        unsafe_allow_html=True,
    )


def _prepare_worklist_df(df: pd.DataFrame) -> pd.DataFrame:
    work_df = df.copy()
    work_df["Lead"] = work_df.apply(_lead_display_name, axis=1)
    work_df["Company"] = work_df["company_name"]
    work_df["Title"] = work_df["job_title"]
    work_df["Score"] = work_df["lead_score"]
    work_df["Category"] = work_df["lead_category"]
    work_df["Route"] = work_df["recommended_route"].map(_display_route)
    work_df["Reason / Notes"] = work_df["reasoning"].fillna("")
    return work_df


def render_full_worklist(scored_df: pd.DataFrame) -> None:
    _render_section_header(
        "Full Worklist",
        "This is the secondary audit layer with the complete scored queue and full rationale.",
        "Audit",
    )
    work_df = _prepare_worklist_df(scored_df)
    primary_columns = ["Lead", "Company", "Title", "Score", "Category", "Route", "Reason / Notes"]
    secondary_columns = ["email", "phone_number", "country", "score_breakdown", "next_step", "project_description"]

    sales_tab, bdr_tab, support_tab, low_fail_tab = st.tabs(
        ["Sales Ready", "BDR Pre-Qualify", "Support Redirect", "Low / Fail"]
    )

    tab_map = {
        "Sales Ready": work_df[work_df["Category"] == "High / Sales Ready"],
        "BDR Pre-Qualify": work_df[work_df["Category"] == "Medium / BDR Pre-Qualify"],
        "Support Redirect": work_df[work_df["Category"] == "Support Redirect"],
        "Low / Fail": work_df[
            work_df["Category"].isin(["Low / Unqualified", "Fail / Spam or Out of Region"])
        ],
    }

    for tab, label in zip(
        [sales_tab, bdr_tab, support_tab, low_fail_tab],
        ["Sales Ready", "BDR Pre-Qualify", "Support Redirect", "Low / Fail"],
    ):
        with tab:
            tab_df = tab_map[label]
            if tab_df.empty:
                _render_empty_card("No rows in this segment", f"{label} does not contain any leads in this batch.")
                continue

            st.dataframe(
                tab_df[primary_columns],
                use_container_width=True,
                hide_index=True,
                row_height=68,
                column_config={
                    **_text_wrap_columns(["Lead", "Company", "Title", "Reason / Notes"]),
                    "Score": st.column_config.NumberColumn("Score", format="%.0f"),
                },
            )

            with st.expander("View contact fields, next steps, and scoring breakdown"):
                available_secondary = [col for col in secondary_columns if col in tab_df.columns]
                st.dataframe(
                    tab_df[["Lead"] + available_secondary],
                    use_container_width=True,
                    hide_index=True,
                    row_height=66,
                    column_config=_text_wrap_columns(["Lead"] + available_secondary),
                )


def _call_plan_sections(df: pd.DataFrame) -> dict:
    working_df = df.copy()
    immediate_df = working_df[working_df["opportunity_timing"] == "Immediate"].sort_values(
        by="lead_score", ascending=False
    )
    future_df = working_df[working_df["opportunity_timing"] == "Future"].sort_values(
        by="lead_score", ascending=False
    )
    route_counts = working_df["recommended_route"].value_counts(dropna=False)
    sales_count = int(route_counts.get("Sales", 0))
    bdr_count = int(route_counts.get("BDR", 0))
    support_count = int(route_counts.get("Support / Technical / Customer Service", 0))
    no_sales_count = int(route_counts.get("No Sales Action", 0))
    disqualify_count = int(route_counts.get("Disqualify", 0))
    non_sales_count = support_count + no_sales_count + disqualify_count

    def build_items(source_df: pd.DataFrame, limit: int) -> list[dict]:
        items = []
        for _, lead in source_df.head(limit).iterrows():
            items.append(
                {
                    "name": _lead_display_name(lead),
                    "company": _safe_text(lead.get("company_name")) or "Unknown Company",
                    "score": f"{float(lead.get('lead_score')):.0f}" if pd.notna(lead.get("lead_score")) else "N/A",
                    "why": _build_call_why(
                        _safe_text(lead.get("project_description")),
                        _safe_text(lead.get("inquiry_type")),
                    ),
                    "angle": _build_call_angle(
                        _safe_text(lead.get("project_description")),
                        _safe_text(lead.get("inquiry_type")),
                    ),
                }
            )
        return items

    return {
        "executive_summary": [
            (
                f"Reviewed {len(working_df):,} leads. {sales_count:,} should go to Sales now, "
                f"{bdr_count:,} need BDR follow-up, and {non_sales_count:,} should be routed away from Sales."
            ),
            (
                f"There are {len(immediate_df):,} immediate opportunities and {len(future_df):,} future opportunities. "
                f"The top call list includes {min(len(immediate_df), 10):,} leads."
            ),
        ],
        "top_calls": build_items(immediate_df, 6),
        "future_follow_up": build_items(future_df, 6),
        "routing_notes": [
            f"BDR queue: {bdr_count:,} leads requiring scope, timing, and buyer-readiness clarification.",
            (
                f"Support Redirect: {support_count:,} | No Sales Action: {no_sales_count:,} | "
                f"Disqualify: {disqualify_count:,}"
            ),
            (
                f"Sales focus improves by keeping {non_sales_count:,} non-sales leads out of the primary call queue."
            ),
        ],
    }


def generate_call_report(df: pd.DataFrame) -> str:
    if df is None or df.empty:
        return "Call Plan\n\nNo scored leads available."

    required = {"lead_score", "recommended_route", "opportunity_timing"}
    missing = required - set(df.columns)
    if missing:
        missing_cols = ", ".join(sorted(missing))
        return (
            "Call Plan\n\n"
            f"Cannot generate report: missing required columns ({missing_cols})."
        )

    sections = _call_plan_sections(df)
    lines = [
        "Call Plan",
        "=" * 9,
        "",
        "1. Executive Summary",
        *sections["executive_summary"],
        "",
        "2. Top Calls",
    ]

    if not sections["top_calls"]:
        lines.append("No immediate opportunities found in this batch.")
    else:
        for idx, item in enumerate(sections["top_calls"], start=1):
            lines.extend(
                [
                    f"{idx}. {item['name']} - {item['company']}",
                    f"   Score: {item['score']}",
                    f"   Why: {item['why']}",
                    f"   Call Angle: {item['angle']}",
                ]
            )

    lines.extend(["", "3. Future Follow-Up"])
    if not sections["future_follow_up"]:
        lines.append("No future follow-up opportunities found in this batch.")
    else:
        for idx, item in enumerate(sections["future_follow_up"], start=1):
            lines.extend(
                [
                    f"{idx}. {item['name']} - {item['company']}",
                    f"   Score: {item['score']}",
                    f"   Why: {item['why']}",
                    f"   Call Angle: {item['angle']}",
                ]
            )

    lines.extend(["", "4. Routing Notes", *sections["routing_notes"]])
    return "\n".join(lines)


def render_call_plan(scored_df: pd.DataFrame) -> None:
    _render_section_header(
        "Call Plan",
        "Generate a polished operator brief for outreach, follow-up, and routing handoff.",
        "Artifact",
    )

    if "call_plan_structured" not in st.session_state:
        _render_empty_card(
            "Call plan not generated yet",
            "Use Generate Call Plan in the action row above to create the outreach brief for this batch."
        )
        return

    sections = st.session_state["call_plan_structured"]

    def render_doc_items(items: list[dict]) -> str:
        if not items:
            return '<div class="muted-text">No leads in this section.</div>'
        return "".join(
            [
                _html_block(
                    f"""
                <div class="doc-item">
                    <div class="doc-item-title">{escape(item['name'])} - {escape(item['company'])}</div>
                    <div class="doc-item-meta">Score {escape(item['score'])}</div>
                    <div class="doc-copy"><strong>Why:</strong> {escape(item['why'])}</div>
                    <div class="doc-copy" style="margin-top: 0.35rem;"><strong>Angle:</strong> {escape(item['angle'])}</div>
                </div>
                """
                )
                for item in items
            ]
        )

    st.markdown(
        _html_block(
            f"""
        <div class="doc-card">
            <div class="doc-section">
                <div class="doc-heading">Executive Summary</div>
                <div class="doc-copy">{escape(sections['executive_summary'][0])}</div>
                <div class="doc-copy" style="margin-top: 0.45rem;">{escape(sections['executive_summary'][1])}</div>
            </div>
            <div class="doc-section">
                <div class="doc-heading">Top Calls</div>
                <div class="doc-list">{render_doc_items(sections['top_calls'])}</div>
            </div>
            <div class="doc-section">
                <div class="doc-heading">Future Follow-Up</div>
                <div class="doc-list">{render_doc_items(sections['future_follow_up'])}</div>
            </div>
            <div class="doc-section">
                <div class="doc-heading">Routing Notes</div>
                <div class="doc-list">
                    {''.join([f'<div class="doc-item"><div class="doc-copy">{escape(note)}</div></div>' for note in sections['routing_notes']])}
                </div>
            </div>
        </div>
        """
        ),
        unsafe_allow_html=True,
    )

    with st.expander("Copy-style text version"):
        st.text_area(
            "Call plan text",
            value=st.session_state["call_plan_text"],
            height=340,
            label_visibility="collapsed",
        )


def render_export_section(scored_df: pd.DataFrame, profile: str) -> None:
    _render_section_header(
        "Export",
        "Download the scored batch in the same CSV structure so the handoff stays intact.",
        "Handoff",
    )
    st.markdown(
        _html_block(
            """
        <div class="export-card">
            <div class="card-label">Scored output</div>
            <div class="card-copy">Use this export for downstream review, routing handoff, or demo submission artifacts.</div>
        </div>
        """
        ),
        unsafe_allow_html=True,
    )
    csv_bytes = scored_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download scored leads as CSV",
        data=csv_bytes,
        file_name=f"scored_leads_{profile}.csv",
        mime="text/csv",
        use_container_width=True,
        key="footer_export_scored_csv",
    )


def render_debug_expander(scored_df: pd.DataFrame, source_label: str) -> None:
    with st.expander("Developer debug"):
        st.write(
            {
                "source": source_label.replace("`", ""),
                "rows": len(scored_df),
                "immediate_count": int((scored_df["opportunity_timing"] == "Immediate").sum()),
                "future_count": int((scored_df["opportunity_timing"] == "Future").sum()),
            }
        )
        st.dataframe(scored_df.head(10), use_container_width=True, hide_index=True)


def _render_table_or_empty(
    df: pd.DataFrame,
    columns: list[str],
    empty_message: str,
    wrap_columns: list[str] | None = None,
) -> None:
    if df.empty:
        st.info(empty_message)
        return

    display_columns = [col for col in columns if col in df.columns]
    st.dataframe(
        df[display_columns],
        use_container_width=True,
        hide_index=True,
        row_height=72,
        column_config=_text_wrap_columns(
            [col for col in (wrap_columns or []) if col in display_columns]
        ),
    )


def calculate_pipeline(profile: str, opportunities: int, **pipeline_values) -> float:
    config = PROFILE_CONFIGS[profile]
    pipeline_model = config.get("pipeline_model")
    pipeline_inputs = config.get("pipeline_inputs", {})

    if pipeline_model == "sqft":
        avg_sqft = pipeline_values.get("avg_sqft", pipeline_inputs.get("default_sqft", 10000))
        price_per_sqft = pipeline_values.get("price_per_sqft", pipeline_inputs.get("price_per_sqft", 1))
        return float(opportunities * avg_sqft * price_per_sqft)

    if pipeline_model == "deal_value":
        avg_deal_value = pipeline_values.get(
            "avg_deal_value",
            pipeline_inputs.get("avg_deal_value", 25000),
        )
        return float(opportunities * avg_deal_value)

    return 0.0


def main() -> None:
    st.set_page_config(page_title="BDR Lead Prioritization Engine", layout="wide")
    _inject_custom_css()

    with st.sidebar:
        st.markdown('<div class="sidebar-title">Upload</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="sidebar-caption">Upload a CSV/XLSX or leave this empty to run the built-in demo batch.</div>',
            unsafe_allow_html=True,
        )
        uploaded_file = st.file_uploader("Upload Lead List", type=["csv", "xlsx"])

        st.markdown('<div class="sidebar-title">ICP Profile</div>', unsafe_allow_html=True)
        profile = st.selectbox("ICP Profile", options=["construction", "saas"], index=0)

        with st.expander("Business assumptions", expanded=False):
            prep_minutes = st.number_input(
                "Prep / review minutes avoided",
                min_value=0,
                value=5,
                step=1,
                key="prep_minutes_input",
            )
            call_minutes = st.number_input(
                "Call minutes avoided",
                min_value=0,
                value=20,
                step=1,
                key="call_minutes_input",
            )
            admin_minutes = st.number_input(
                "Admin / logging minutes avoided",
                min_value=0,
                value=10,
                step=1,
                key="admin_minutes_input",
            )

            pipeline_config = PROFILE_CONFIGS[profile]
            pipeline_model = pipeline_config.get("pipeline_model")
            pipeline_inputs = pipeline_config.get("pipeline_inputs", {})

            if pipeline_model == "sqft":
                avg_sqft = st.number_input(
                    "Estimated project size (sq ft)",
                    min_value=0.0,
                    value=float(pipeline_inputs.get("default_sqft", 10000)),
                    step=500.0,
                    key="avg_project_sqft_input",
                )
                price_per_sqft = st.number_input(
                    "Price per sq ft",
                    min_value=0.0,
                    value=float(pipeline_inputs.get("price_per_sqft", 1)),
                    step=0.25,
                    key="price_per_sqft_input",
                )
            elif pipeline_model == "deal_value":
                avg_deal_value = st.number_input(
                    "Average deal value",
                    min_value=0.0,
                    value=float(pipeline_inputs.get("avg_deal_value", 25000)),
                    step=1000.0,
                    key="avg_deal_value_input",
                )

            estimated_win_rate = st.number_input(
                "Estimated win rate",
                min_value=0.0,
                max_value=1.0,
                value=0.20,
                step=0.01,
                format="%.2f",
                key="win_rate_input",
            )
            estimated_batches_per_week = st.number_input(
                "Similar lead batches per week",
                min_value=1,
                value=1,
                step=1,
                key="batches_per_week_input",
            )

    pipeline_config = PROFILE_CONFIGS[profile]
    pipeline_model = pipeline_config.get("pipeline_model")
    pipeline_inputs = pipeline_config.get("pipeline_inputs", {})

    source_label = ""
    using_demo_data = uploaded_file is None
    try:
        if uploaded_file is not None:
            source_df = read_uploaded_file(uploaded_file)
            source_label = f"Uploaded file: `{uploaded_file.name}`"
        else:
            source_df = load_demo_data(profile)
            source_label = f"No file uploaded. Loaded demo data: `{DEMO_FILES[profile].name}`"
    except Exception as exc:
        st.error(f"Could not load input data: {exc}")
        return

    try:
        scored_df = score_leads(source_df, profile)
    except Exception as exc:
        st.error(f"Could not score leads: {exc}")
        return

    total_leads = len(scored_df)
    high_count = get_category_count(scored_df, "High / Sales Ready")
    immediate_count = int((scored_df["opportunity_timing"] == "Immediate").sum())
    future_count = int((scored_df["opportunity_timing"] == "Future").sum())
    opportunities_created = immediate_count + future_count
    support_count = get_category_count(scored_df, "Support Redirect")
    low_count = get_category_count(scored_df, "Low / Unqualified")
    fail_count = get_category_count(scored_df, "Fail / Spam or Out of Region")
    low_fail_count = low_count + fail_count
    routed_away_count = support_count + low_fail_count
    missing_context_count = int(
        source_df.apply(
            lambda row: (
                not bool(row.get("project_intent_flag"))
                or pd.isna(row.get("project_description"))
                or str(row.get("project_description")).strip() == ""
                or str(row.get("project_description")).strip().lower() in LOW_CONTEXT_PHRASES
            ),
            axis=1,
        ).sum()
    )
    missing_context_percent = (missing_context_count / total_leads) if total_leads else 0.0

    minutes_recovered_per_avoided_lead = prep_minutes + call_minutes + admin_minutes
    estimated_bdr_minutes_recovered = int(routed_away_count * minutes_recovered_per_avoided_lead)
    estimated_bdr_hours_recovered = estimated_bdr_minutes_recovered / 60 if estimated_bdr_minutes_recovered else 0
    projected_weekly_bdr_minutes_recovered = int(estimated_bdr_minutes_recovered * estimated_batches_per_week)
    projected_weekly_bdr_hours_recovered = (
        projected_weekly_bdr_minutes_recovered / 60 if projected_weekly_bdr_minutes_recovered else 0
    )

    if pipeline_model == "sqft":
        estimated_pipeline_value = calculate_pipeline(
            profile,
            opportunities_created,
            avg_sqft=avg_sqft,
            price_per_sqft=price_per_sqft,
        )
    elif pipeline_model == "deal_value":
        estimated_pipeline_value = calculate_pipeline(
            profile,
            opportunities_created,
            avg_deal_value=avg_deal_value,
        )
    else:
        estimated_pipeline_value = 0.0

    estimated_revenue_value = float(estimated_pipeline_value * estimated_win_rate)
    top_immediate_df = scored_df[scored_df["opportunity_timing"] == "Immediate"].sort_values(
        by="lead_score", ascending=False
    )
    future_follow_up_df = scored_df[scored_df["opportunity_timing"] == "Future"].sort_values(
        by="lead_score", ascending=False
    )
    csv_bytes = scored_df.to_csv(index=False).encode("utf-8")

    _render_page_header(source_label, using_demo_data)
    st.markdown('<div class="section-spacer"></div>', unsafe_allow_html=True)
    render_command_center(
        scored_df=scored_df,
        total_leads=total_leads,
        immediate_count=immediate_count,
        future_count=future_count,
        routed_away_count=routed_away_count,
        estimated_pipeline_value=estimated_pipeline_value,
        estimated_bdr_hours_recovered=estimated_bdr_hours_recovered,
        csv_bytes=csv_bytes,
        profile=profile,
    )
    st.markdown('<div class="section-spacer"></div>', unsafe_allow_html=True)

    call_now_tab, future_tab, call_plan_tab, audit_tab = st.tabs(
        ["Call Now", "Future Follow-Up", "Call Plan", "Audit / Routing"]
    )

    with call_now_tab:
        render_lead_queue(
            "Call Now",
            "This is the live queue. The first five leads should make the first calls obvious in seconds.",
            top_immediate_df,
            "No immediate opportunities were found in this batch.",
            "View full Call Now table",
            theme="positive",
            key_prefix="call_now",
        )

    with future_tab:
        render_lead_queue(
            "Future Follow-Up",
            "These leads are promising but better suited to nurture, scheduled follow-up, or a later touch.",
            future_follow_up_df,
            "No future follow-up opportunities were found in this batch.",
            "View full Future Follow-Up table",
            theme="warn",
            key_prefix="future_follow_up",
        )

    with call_plan_tab:
        render_call_plan(scored_df)

    with audit_tab:
        render_routing_overview(scored_df)
        with st.expander("Open full worklist and audit tables", expanded=False):
            render_full_worklist(scored_df)

    render_export_section(scored_df, profile)

    with st.expander("Metrics & assumptions", expanded=False):
        metric_cols = st.columns(4)
        metric_cols[0].metric("High / Sales Ready", f"{high_count:,}")
        metric_cols[1].metric("Missing Context", f"{missing_context_count:,} ({missing_context_percent:.1%})")
        metric_cols[2].metric("Forecasted Revenue", f"${estimated_revenue_value:,.0f}")
        metric_cols[3].metric(
            "Weekly Time Projection",
            f"{projected_weekly_bdr_minutes_recovered:,} min / {projected_weekly_bdr_hours_recovered:.1f} hrs",
        )
        st.markdown(
            "\n".join(
                [
                    "- Batch time recovery uses prep, call, and admin/logging minutes for leads routed away from manual Sales or BDR handling.",
                    "- Pipeline is estimated from opportunities created using the active profile's pipeline model.",
                    "- Forecasted revenue is a demo-only estimate based on estimated pipeline multiplied by the win-rate setting.",
                    "- Weekly time projection scales the current batch by the number of similar batches expected per week.",
                ]
            )
        )

    render_debug_expander(scored_df, source_label)

    st.markdown(
        _html_block(
            """
        <div class="footer-card">
            <div class="muted-text">
                Built with Codex as a local demo for lead prioritization and sales workflow analysis.
            </div>
        </div>
        """
        ),
        unsafe_allow_html=True,
    )

if __name__ == "__main__":
    main()
