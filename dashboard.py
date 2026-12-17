"""Parent Portal & iSprout AI: six-section prototype with cited-answer review and finding-source filters."""

from __future__ import annotations

import html
import hashlib
import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src.beta_testing import render_beta_testing
from src.dashboard_extensions import (
    aggregate_engagement,
    aggregate_portal_usage,
    aggregate_topic_trend,
    conversation_intensity,
    conversation_quality_trend,
    engagement_funnel,
    entry_point_performance,
    filter_rows as filter_extension_rows,
    language_distribution,
    operational_demo,
    operational_latency_samples,
    portal_activity_heatmap,
    portal_summary,
    portal_user_mix,
    question_input_types,
    time_bucket,
)
from src.feedback_analysis import (parse_feedback_reasons, normalise_feedback_submissions,
                                   feedback_reason_summary, feedback_reason_matrix)
from src.metric_traceability import metric_traceability


PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_DATA_ROOT = PROJECT_ROOT / "outputs" / "tables"
EXPECTED_ENTRY_POINTS = [
    "bottom_nav", "ws_quick_replies", "lp_quick_replies", "about_us",
]
OFFICIAL_FEEDBACK_REASONS = [
    "Wrong information", "Missing details", "Not relevant", "Hard to understand",
    "Slow or not working", "Something else",
]
FEEDBACK_SMALL_SAMPLE_THRESHOLD = 5
FEEDBACK_REASON_GUIDANCE = {
    "Wrong information": (
        "Some parents indicated that an answer did not match the information they expected.",
        "Review the linked cases for possible accuracy, context, or expectation gaps.",
    ),
    "Missing details": (
        "This may indicate that some answers were relevant but did not provide enough useful detail.",
        "Check the affected question categories, then inspect whether linked responses need clearer next steps or fuller coverage.",
    ),
    "Not relevant": (
        "This may indicate a mismatch between the parent’s question and the answer provided.",
        "Review the linked questions and responses for intent recognition or relevance issues.",
    ),
    "Hard to understand": (
        "This may indicate that some answers were difficult to follow.",
        "Review the linked responses for language, structure, and clarity.",
    ),
    "Slow or not working": (
        "This may point to an interaction or performance issue rather than response content.",
        "Review the linked cases alongside available technical or performance information.",
    ),
    "Something else": (
        "The selected option does not identify a specific issue on its own.",
        "Prioritise cases with written feedback to understand what the parent experienced.",
    ),
}
FEATURE_INTEREST_MIN_QUERIES = 30
FEATURE_INTEREST_MIN_ESTABLISHED_FEATURES = 3
FEATURE_INTEREST_MIN_QUERIES_PER_FEATURE = 3

PAGES = {
    "Parent Portal Reach": {
        "icon": "◫",
        "group": "OVERVIEW & USAGE",
        "purpose": "Understand synthetic Parent Portal reach, activity patterns, and tracked portal interactions.",
    },
    "Sprout Usage": {
        "icon": "◉",
        "group": "OVERVIEW & USAGE",
        "purpose": "Understand how the synthetic prototype is used, including input method and conversation depth.",
    },
    "Entry & Journey": {
        "icon": "↳",
        "group": "OVERVIEW & USAGE",
        "purpose": "Follow the synthetic journey from Parent Portal entry to an active Sprout conversation.",
    },
    "Topics & Trends": {
        "icon": "◎",
        "group": "PARENT NEEDS",
        "purpose": "Understand which parent needs appear most often and how question volume changes over time.",
    },
    "Repeated Questions": {
        "icon": "≋",
        "group": "PARENT NEEDS",
        "purpose": "Review recurring or rephrased questions that may warrant clearer content or support.",
    },
    "Feedback Overview": {
        "icon": "◇",
        "group": "FEEDBACK & QUALITY",
        "purpose": "Compare positive and negative Sprout feedback, then inspect the reasons behind negative ratings.",
    },
    "Explore Feedback Cases": {
        "icon": "⌕",
        "group": "FEEDBACK & QUALITY",
        "purpose": "Inspect complete synthetic feedback cases while preserving the current filtering workflow.",
    },
    "Operations & AI Quality": {
        "icon": "△",
        "group": "OPERATIONS",
        "purpose": "Explore the proposed service, review, and cost measures needed for operational oversight.",
    },
}

# Page Navigator labels map to the existing, independently sourced visual groups.
REPORT_PAGES = {
    "Portal Reach & Engagement": {"Reach & Engagement": "Parent Portal Reach"},
    "Sprout Usage & Journey": {"Usage": "Sprout Usage", "Journey": "Entry & Journey"},
    "Parent Needs": {"Topic Trends": "Topics & Trends", "Recurring Questions": "Repeated Questions"},
    "Feedback & Quality": {"Overview": "Feedback Overview", "Cases": "Explore Feedback Cases"},
    "Operations & AI Quality": {"Operations": "Operations & AI Quality"},
}
REPORT_FOR_VIEW = {
    view: title for title, views in REPORT_PAGES.items() for view in views.values()
}
_integrated_page = ContextVar("integrated_main_page", default=False)
_visual_key = ContextVar("main_visual_key", default="")
INTEGRATED_HEIGHTS = {
    "question_input_types": 100, "conversation_intensity": 100,
    "journey_funnel": 320, "conversation_activity": 165, "entry_performance": 165,
    "topic_distribution": 200, "question_volume_trend": 200,
    "repeated_clusters": 300, "feedback_balance": 235, "feedback_reasons": 255,
}

OUTPUT_FILES = {
    "engagement_kpis": "engagement/engagement_kpis.csv",
    "engagement_daily": "engagement/engagement_daily.csv",
    "engagement_by_user_type": "engagement/engagement_by_user_type.csv",
    "entry_point_effectiveness": "engagement/entry_point_effectiveness.csv",
    "feedback_summary": "engagement/feedback_summary.csv",
    "topic_summary": "parent_needs/topic_summary.csv",
    "topic_weekly_trend": "parent_needs/topic_weekly_trend.csv",
    "repeated_question_clusters": "parent_needs/repeated_question_clusters.csv",
    "feature_interest_summary": "parent_needs/feature_interest_summary.csv",
    "priority_topics": "quality/priority_topics.csv",
    "cleaned_ga_events": "cleaned/cleaned_ga_events.csv",
    "cleaned_conversations": "cleaned/cleaned_conversations.csv",
    **{name: f"feedback/{name}.csv" for name in [
        'feedback_overview', 'feedback_reason_summary', 'feedback_reason_by_category',
        'feedback_reason_matrix', 'feedback_cases', 'feedback_case_reasons']},
}


def dashboard_data_root() -> Path:
    """Use project-relative exports; the override supports deployment/testing."""
    configured = os.environ.get("SPROUT_DASHBOARD_DATA_ROOT")
    return Path(configured).expanduser() if configured else DEFAULT_DATA_ROOT


@st.cache_data(show_spinner=False)
def load_output(data_root: str, relative_path: str, file_version: tuple = ()) -> pd.DataFrame:
    """Read an output safely; optional missing or malformed files become empty."""
    path = Path(data_root) / relative_path
    if not path.is_file():
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except (OSError, pd.errors.ParserError, UnicodeDecodeError):
        return pd.DataFrame()


def load_dashboard_tables(data_root: Path) -> dict[str, pd.DataFrame]:
    return {
        name: load_output(str(data_root), relative_path, (
            (data_root / relative_path).stat().st_mtime_ns,
            (data_root / relative_path).stat().st_size,
        ) if (data_root / relative_path).is_file() else ())
        for name, relative_path in OUTPUT_FILES.items()
    }


def _show_missing(message: str) -> None:
    st.info(f"{message} This optional output is not currently available.")


def _values(tables: list[pd.DataFrame], column: str) -> list[str]:
    found: set[str] = set()
    for table in tables:
        if column in table:
            found.update(table[column].dropna().astype(str).str.strip())
    return sorted(value for value in found if value)


def _human_label(value: str) -> str:
    labels = {
        "bottom_nav": "Bottom navigation",
        "ws_quick_replies": "Wellbeing Snapshot quick replies",
        "lp_quick_replies": "Lifestyle Prescription quick replies",
        "about_us": "About Us",
        "pre_lq": "Before Lifestyle Questionnaire",
        "post_lq": "After Lifestyle Questionnaire",
        "post_screening": "After health screening",
        "entry_sessions": "Entered Sprout AI",
        "active_chat_sessions": "Started a conversation",
        "chat_messages_sent": "User messages sent",
    }
    return labels.get(value, value.replace("_", " ").title())


def _filter(
    table: pd.DataFrame,
    *,
    environment: str = "All",
    topics: list[str] | None = None,
    stages: list[str] | None = None,
    entry_points: list[str] | None = None,
    date_range: tuple[date, date] | None = None,
    date_column: str | None = None,
) -> pd.DataFrame:
    result = table.copy()
    if environment != "All" and "beta_or_production" in result:
        result = result.loc[result["beta_or_production"].astype(str).eq(environment)]
    if topics and "primary_topic" in result:
        result = result.loc[result["primary_topic"].isin(topics)]
    if stages and "user_type" in result:
        result = result.loc[result["user_type"].isin(stages)]
    if entry_points and "entry_point" in result:
        result = result.loc[result["entry_point"].isin(entry_points)]
    if date_range and date_column and date_column in result:
        dates = pd.to_datetime(result[date_column], errors="coerce").dt.date
        result = result.loc[dates.between(*date_range)]
    return result.reset_index(drop=True)


def _numeric(table: pd.DataFrame, column: str) -> pd.Series:
    if column not in table:
        return pd.Series(0.0, index=table.index, dtype=float)
    return pd.to_numeric(table[column], errors="coerce").fillna(0)


def _safe_rate(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator else None


def _format_count(value: float | None) -> str:
    return "—" if value is None or pd.isna(value) else f"{value:,.0f}"


def _format_number(value: float | None) -> str:
    return "—" if value is None or pd.isna(value) else f"{value:,.2f}"


def _format_rate(value: float | None) -> str:
    return "—" if value is None or pd.isna(value) else f"{value:.1%}"


def _metric_value(kpis: pd.DataFrame, metric: str) -> float | None:
    if kpis.empty or not {"metric", "value"}.issubset(kpis.columns):
        return None
    values = pd.to_numeric(
        kpis.loc[kpis["metric"].eq(metric), "value"], errors="coerce"
    ).dropna()
    return float(values.iloc[0]) if len(values) else None


def _date_control(
    table: pd.DataFrame,
    column: str,
    *,
    key: str,
) -> tuple[date, date] | None:
    if column not in table:
        return None
    dates = pd.to_datetime(table[column], errors="coerce").dropna().dt.date
    if dates.empty:
        return None
    bounds = (dates.min(), dates.max())
    selected = st.date_input(
        "Date range", value=bounds, min_value=bounds[0], max_value=bounds[1], key=key,
    )
    if isinstance(selected, (tuple, list)) and len(selected) == 2:
        return selected[0], selected[1]
    if isinstance(selected, date):
        return selected, selected
    return bounds


def _environment_control(
    tables: list[pd.DataFrame],
    *,
    key: str,
) -> str:
    environments = _values(tables, "beta_or_production")
    if len(environments) <= 1:
        return environments[0] if environments else "All"
    return st.selectbox("Environment", ["All", *environments], key=key)


def _display_table(
    table: pd.DataFrame,
    columns: list[str],
    labels: dict[str, str],
    rate_columns: set[str] | None = None,
    height: int | None = None,
) -> None:
    available = [column for column in columns if column in table]
    if not available:
        _show_missing("The requested fields could not be found.")
        return
    view = table[available].copy()
    for column in rate_columns or set():
        if column in view:
            view[column] = pd.to_numeric(view[column], errors="coerce").map(_format_rate)
    if height is None:
        st.dataframe(view.rename(columns=labels), hide_index=True, width="stretch")
    else:
        st.dataframe(view.rename(columns=labels), hide_index=True, width="stretch", height=height)


def _story(what_happened: str, why_it_matters: str, what_to_review: str) -> None:
    """Explain a finding without asking the reader to interpret the visual."""
    first, second, third = st.columns(3)
    with first:
        st.markdown("**What happened?**")
        st.write(what_happened)
    with second:
        st.markdown("**Why does it matter?**")
        st.write(why_it_matters)
    with third:
        st.markdown("**What should we review?**")
        st.write(what_to_review)


def _engagement_values(
    filtered_daily: pd.DataFrame,
    source_daily: pd.DataFrame,
    kpis: pd.DataFrame,
) -> dict[str, float | None]:
    if source_daily.empty:
        return {
            "entries": _metric_value(kpis, "chat_sessions"),
            "active": _metric_value(kpis, "active_chat_sessions"),
            "activation": _metric_value(kpis, "chat_activation_rate"),
            "messages": _metric_value(kpis, "chat_messages"),
            "depth": _metric_value(kpis, "messages_per_active_session"),
        }
    if filtered_daily.empty:
        return {name: None for name in ["entries", "active", "activation", "messages", "depth"]}
    entries = float(_numeric(filtered_daily, "entry_sessions").sum())
    entry_sessions = float(_numeric(filtered_daily, "entry_sessions").sum())
    active = float(_numeric(filtered_daily, "active_chat_sessions").sum())
    messages = float(_numeric(filtered_daily, "chat_messages_sent").sum())
    return {
        "entries": entries,
        "active": active,
        "activation": _safe_rate(active, entry_sessions),
        "messages": messages,
        "depth": _safe_rate(messages, active),
    }


def engagement_trend_figure(daily: pd.DataFrame, mode: str = "Both") -> go.Figure:
    measures = {"Started conversations": "active_chat_sessions", "User messages sent": "chat_messages_sent"}
    figure = go.Figure()
    for label, column in measures.items():
        if column in daily and (mode == "Both" or mode == label):
            figure.add_scatter(
                x=daily["event_date"], y=daily[column], name=label,
                mode="lines+markers",
                line=dict(color="#167C80" if label == "Started conversations" else "#B66832", width=2.5),
                marker=dict(size=5),
            )
    figure.update_layout(
        title="Engagement over time" if mode == "Both" else f"{mode} over time",
        height=245, hovermode="x unified", yaxis_title="Count", xaxis_title="Date",
        title_y=.97, title_yanchor="top",
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
        margin=dict(l=10, r=10, t=95, b=38),
    )
    figure.update_xaxes(tickangle=0, nticks=4, tickformat="%d %b")
    figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero")
    return figure


def _grouped_item(title: object, metadata: object, *, reasons=(), note: str = "") -> None:
    """Render related text as one unit; escape all data-driven content."""
    chips = "".join(
        f'<span class="reason-chip">{html.escape(str(reason))}</span>'
        for reason in reasons
    )
    st.markdown(
        '<div class="grouped-item">'
        f'<div class="grouped-item-title">{html.escape(str(title))}</div>'
        f'<div class="grouped-item-meta">{html.escape(str(metadata))}</div>'
        + (f'<div class="grouped-item-reasons">{chips}</div>' if chips else "")
        + (f'<div class="grouped-item-meta">{html.escape(note)}</div>' if note else "")
        + '</div>',
        unsafe_allow_html=True,
    )


def _summary_item(label: str, value: object, *, note: str = "") -> None:
    st.html(
        '<div class="summary-insight">'
        f'<div class="summary-value">{html.escape(str(value))}</div>'
        f'<div class="summary-descriptor">{html.escape(label)}</div>'
        + (f'<div class="summary-note">{html.escape(note)}</div>' if note else "")
        + '</div>',
    )


def _summary_heading(title: str) -> None:
    st.html(f'<h4 class="summary-heading">{html.escape(title)}</h4>')


def _metric_status(text: str = "Illustrative data · pending technical validation") -> None:
    st.markdown(
        f'<span class="metric-status">{html.escape(text)}</span>',
        unsafe_allow_html=True,
    )


PLOTLY_CONFIG = {
    "displaylogo": False,
    "responsive": True,
    "modeBarButtonsToRemove": [
        "lasso2d", "select2d", "zoomIn2d", "zoomOut2d", "autoScale2d",
    ],
}


def _apply_chart_category(chart_key: str, target_key: str, axis: str) -> None:
    chart_state = st.session_state.get(chart_key)
    if chart_state is None:
        return
    points = chart_state.selection.points
    if points:
        value = points[-1].get(axis)
        if axis == "customdata" and isinstance(value, (list, tuple)):
            value = value[0]
        if value is not None:
            st.session_state[target_key] = value
            _set_report_detail(None)
            if target_key == "explorer_reason":
                st.session_state["explorer_category"] = None


def _plotly_chart(
    figure: go.Figure, *, selection_key: str | None = None, category_axis: str = "y",
) -> None:
    """Render charts with one unobtrusive, consistent interaction toolbar."""
    figure.update_layout(
        autosize=True,
        font={"family": "Arial, Helvetica, sans-serif"},
    )
    figure.update_xaxes(automargin=True)
    figure.update_yaxes(automargin=True)
    if _integrated_page.get():
        height = INTEGRATED_HEIGHTS.get(_visual_key.get())
        if height:
            figure.update_layout(height=height, font_size=11)
            if _visual_key.get() in {"question_input_types", "conversation_intensity"}:
                figure.update_layout(margin_t=5, margin_b=38)
                figure.update_xaxes(title_standoff=7, title_font_size=10, tickfont_size=10)
            if _visual_key.get() == "conversation_activity":
                figure.update_layout(title_text="", margin_t=40, margin_b=32)
            if _visual_key.get() == "question_volume_trend":
                figure.update_layout(margin_t=50, legend_font_size=10)
                figure.update_yaxes(dtick=None, nticks=4)
            if _visual_key.get() == "topic_distribution":
                figure.update_yaxes(tickmode="array", tickvals=list(figure.data[0].y), tickfont_size=10)
            if _visual_key.get() == "repeated_clusters":
                figure.update_yaxes(tickfont_size=10)
    if selection_key is None:
        st.plotly_chart(figure, width="stretch", config=PLOTLY_CONFIG)
        return
    chart_key = f"chart_{selection_key}_{st.session_state.get('chart_reset', 0)}"
    figure.update_layout(clickmode="event+select")
    st.plotly_chart(
        figure, key=chart_key, width="stretch", config=PLOTLY_CONFIG,
        selection_mode="points",
        on_select=lambda: _apply_chart_category(chart_key, selection_key, category_axis),
    )


def _chart_heading(title: str, subtitle: str = "") -> None:
    """Keep a chart title and its explanation visually attached."""
    explanation = f'<div class="chart-subtitle">{html.escape(subtitle)}</div>' if subtitle and not _integrated_page.get() else ""
    st.html(f'<div class="chart-heading"><h4 class="chart-title">{html.escape(title)}</h4>{explanation}</div>')


def _chart_caption(text: str) -> None:
    """Render a readable card footer that remains inside its card boundary."""
    if not _integrated_page.get():
        st.caption(text)


@contextmanager
def _chart_card(title: str, subtitle: str = "", *, key: str):
    """Provide one flexible title / visual / caption card structure."""
    if _integrated_page.get():
        title = {
            "conversation_activity": "Conversation activity trend · all routes",
            "journey_funnel": "User engagement funnel · all routes",
            "repeated_clusters": "Largest repeated-question clusters · all dates",
        }.get(key, title)
    with st.container(border=True, key=f"chart_card_{key}"):
        _chart_heading(title, subtitle)
        token = _visual_key.set(key)
        try:
            yield
        finally:
            _visual_key.reset(token)


@contextmanager
def _summary_card(title: str, *, key: str):
    """Use the shared card shell while preserving summary-card hierarchy."""
    height = 55 if _integrated_page.get() and key in {"conversation_activity_summary", "entry_summary", "question_trend_summary"} else "content"
    with st.container(border=True, height=height, key=f"chart_card_{key}"):
        _summary_heading(title)
        yield


def _render_audience_mix(mix: pd.DataFrame) -> None:
    """Render a compact, accessible comparison without a large label gutter."""
    if mix.empty or not {"user_type", "user_count"}.issubset(mix):
        st.info("No audience mix is available for the selected period.")
        return
    counts: dict[str, float] = {}
    for _, row in mix.iterrows():
        value = pd.to_numeric(row["user_count"], errors="coerce")
        counts[str(row["user_type"]).strip()] = 0 if pd.isna(value) else float(value)
    categories = [("Returning", "Returning users", "#167C80"),
                  ("First-time", "First-time users", "#4F7FA3")]
    total = sum(max(counts.get(source, 0), 0) for _, source, _ in categories)
    definitions_complete = all(source in counts for _, source, _ in categories) and total > 0
    if total <= 0:
        st.info("No users were recorded for the selected period.")
        return
    rows = []
    for label, source, color in categories:
        count = max(counts.get(source, 0), 0)
        share = count / total
        share_text = f'<span class="audience-share">{share:.1%}</span>' if definitions_complete else ""
        rows.append(
            '<div class="audience-row">'
            '<div class="audience-row-header">'
            f'<span class="audience-label">{label}</span>'
            f'<span class="audience-count">{count:,.0f}</span>{share_text}'
            '</div>'
            '<div class="audience-track" aria-hidden="true">'
            f'<span class="audience-fill" style="width:{share:.3%};background:{color}"></span>'
            '</div></div>'
        )
    st.markdown(
        '<div class="audience-mix" role="img" '
        f'aria-label="Returning users {counts.get("Returning users", 0):,.0f}; '
        f'First-time users {counts.get("First-time users", 0):,.0f}">'
        + "".join(rows) + '</div>',
        unsafe_allow_html=True,
    )


def _section_intro(title: str, description: str = "") -> None:
    if _integrated_page.get():
        return
    st.markdown(f"### {title}")
    if description:
        st.html(f'<div class="section-description">{html.escape(description)}</div>')


def _toggle_report_detail(detail: tuple[str, str]) -> None:
    current = st.session_state.get("main_report_detail")
    st.session_state["main_report_detail"] = None if current == detail else detail


def _set_report_detail(detail: tuple[str, str] | None) -> None:
    st.session_state["main_report_detail"] = detail


_detail_destination = ContextVar("main_report_detail_destination", default=None)


@contextmanager
def report_detail(label: str, *, identity: str = "", height: int = 220):
    """Render one fixed detail view in the report body."""
    detail = (label, identity)
    button_key = hashlib.sha256(repr(detail).encode()).hexdigest()[:16]
    is_open = st.session_state.get("main_report_detail") == detail
    with st.container(key=f"report_detail_group_{button_key}"):
        st.button(
            f"Close {label}" if is_open else label,
            key=f"report_detail_open_{button_key}", width="stretch",
            on_click=_toggle_report_detail, args=(detail,),
        )
        destination = _detail_destination.get()
        if is_open and destination is not None:
            with destination:
                yield True
        else:
            yield False


def render_metric_traceability(page: str) -> None:
    """Expose a compact audit trail from business metric to dashboard visual."""
    views = REPORT_PAGES[REPORT_FOR_VIEW[page]].values() if _integrated_page.get() else [page]
    mapping = pd.concat([metric_traceability(view) for view in views], ignore_index=True).drop_duplicates()
    if mapping.empty:
        return
    with report_detail("Metric traceability") as opened:
        if opened:
            st.caption(
                "Stable prototype mapping aligned to the available reviewed metrics crosswalk. "
                "Shown and Partial use bundled synthetic data; Proposed and Requires Validation are not production claims."
            )
            st.dataframe(mapping, hide_index=True, width="stretch", height=190)


def _available_date_bounds(tables: dict[str, pd.DataFrame]) -> tuple[date, date] | None:
    """Find the usable synthetic date range across the report's record-level tables."""
    dates: list[pd.Series] = []
    for name, column in [
        ("cleaned_ga_events", "event_timestamp"),
        ("cleaned_conversations", "timestamp"),
        ("engagement_daily", "event_date"),
    ]:
        table = tables.get(name, pd.DataFrame())
        if column in table:
            parsed = pd.to_datetime(table[column], errors="coerce", utc=True).dropna().dt.date
            if not parsed.empty:
                dates.append(parsed)
    if not dates:
        return None
    combined = pd.concat(dates, ignore_index=True)
    return combined.min(), combined.max()


def _reset_global_filters() -> None:
    st.session_state["main_report_detail"] = None
    # Assign widget defaults explicitly. Removing a segmented-control key in a
    # callback can let the browser resubmit its previous selection on the next
    # interaction, leaving the visible control and calculated grain out of sync.
    st.session_state["global_period"] = "Last 90 available days"
    st.session_state["global_granularity"] = "Week"
    st.session_state["chart_reset"] = st.session_state.get("chart_reset", 0) + 1
    st.session_state["needs_trend_topic"] = "Top 3 topics"
    st.session_state["engagement_entry_points"] = []
    st.session_state["repeated_selected"] = "All clusters"
    for key in ("feedback_selected", "entry_chart_label", "portal_chart_period",
                "explorer_reason", "explorer_category"):
        st.session_state.pop(key, None)
    for key in ["global_custom_dates", "global_environment"]:
        st.session_state.pop(key, None)


def render_report_header(
    page: str, tables: dict[str, pd.DataFrame], subpage: str | None = None,
) -> dict[str, object]:
    """Render the shared report heading and return one consistent filter contract."""
    st.title(REPORT_FOR_VIEW[page])
    st.caption(PAGES[page]["purpose"])
    st.markdown(
        '<span class="demo-indicator">SYNTHETIC / PROTOTYPE DATA — DEMONSTRATION ONLY</span>',
        unsafe_allow_html=True,
    )

    bounds = _available_date_bounds(tables)
    period_point = st.session_state.pop("portal_chart_period", None)
    if period_point and bounds:
        timestamp = pd.to_datetime(period_point, errors="coerce")
        if pd.notna(timestamp):
            grain = st.session_state.get("global_granularity", "Week")
            start = timestamp.date()
            end = (timestamp + pd.offsets.MonthEnd(0)).date() if grain == "Month" else (
                timestamp + pd.Timedelta(days=6 if grain == "Week" else 0)
            ).date()
            start, end = max(start, bounds[0]), min(end, bounds[1])
            if start <= end:
                st.session_state["global_period"] = "Custom"
                st.session_state["global_custom_dates"] = (start, end)
    environments = _values(
        [tables.get("cleaned_ga_events", pd.DataFrame()),
         tables.get("cleaned_conversations", pd.DataFrame())],
        "beta_or_production",
    )
    if "global_period" not in st.session_state:
        st.session_state["global_period"] = "Last 90 available days"
    if st.session_state.get("global_granularity") not in {"Day", "Week", "Month"}:
        st.session_state["global_granularity"] = "Week"
    with st.container(key="global_filter_toolbar"):
        period_col, date_col, grain_col, reset_col = st.columns(
            [1.45, 1.45, 1.35, .72], vertical_alignment="bottom"
        )
        with period_col:
            st.markdown('<div class="filter-label">Period</div>', unsafe_allow_html=True)
            preset = st.selectbox(
                "Period",
                ["Last 7 available days", "Last 30 available days", "Last 90 available days", "Custom"],
                key="global_period",
                label_visibility="collapsed",
            )
        with grain_col:
            st.markdown('<div class="filter-label">Time granularity</div>', unsafe_allow_html=True)
            selected_granularity = st.segmented_control(
                "Time granularity", ["Day", "Week", "Month"],
                key="global_granularity",
                label_visibility="collapsed",
            )
            granularity = selected_granularity or "Week"
        with reset_col:
            st.markdown(
                '<div class="filter-label filter-label-spacer" aria-hidden="true">Action</div>',
                unsafe_allow_html=True,
            )
            st.button(
                "Clear All Filters", key="reset_global_filters", width="stretch",
                on_click=_reset_global_filters,
            )

        if bounds is None:
            date_range = None
            with date_col:
                st.markdown('<div class="filter-label">Selected dates</div>', unsafe_allow_html=True)
                st.markdown('<div class="filter-date">No dated records</div>', unsafe_allow_html=True)
        elif preset == "Custom":
            with date_col:
                st.markdown('<div class="filter-label">Selected dates</div>', unsafe_allow_html=True)
                selected = st.date_input(
                    "Custom date range", value=bounds, min_value=bounds[0],
                    max_value=bounds[1], key="global_custom_dates",
                    label_visibility="collapsed",
                )
            date_range = (
                (selected[0], selected[1])
                if isinstance(selected, (tuple, list)) and len(selected) == 2
                else (selected, selected) if isinstance(selected, date) else bounds
            )
        else:
            days = {"Last 7 available days": 7, "Last 30 available days": 30,
                    "Last 90 available days": 90}[preset]
            date_range = (max(bounds[0], bounds[1] - pd.Timedelta(days=days - 1)), bounds[1])
            with date_col:
                st.markdown('<div class="filter-label">Selected dates</div>', unsafe_allow_html=True)
                st.markdown(
                    f'<div class="filter-date">{date_range[0]:%d %b} – {date_range[1]:%d %b %Y}</div>',
                    unsafe_allow_html=True,
                )
    if len(environments) > 1:
        with st.popover("Advanced filters"):
            environment = st.selectbox(
                "Environment", ["All", *environments], key="global_environment",
            )
    else:
        environment = environments[0] if environments else "All"
    return {
        "date_range": date_range,
        "granularity": granularity,
        "environment": environment,
    }


def _set_active_page(page: str) -> None:
    _set_report_detail(None)
    st.session_state["active_report_page"] = page


def _set_active_section(section: str) -> None:
    _set_report_detail(None)
    st.session_state["active_dashboard_section"] = section
    st.query_params["section"] = "beta" if section == "Beta Testing" else "main"


def render_sidebar_navigation() -> tuple[str, str]:
    """Render one compact primary navigation that persists through reruns."""
    if st.session_state.get("active_report_page") not in PAGES:
        st.session_state["active_report_page"] = next(iter(PAGES))
    if st.session_state.get("active_dashboard_section") not in {"Main Dashboard", "Beta Testing"}:
        st.session_state["active_dashboard_section"] = (
            "Beta Testing" if st.query_params.get("section") == "beta" else "Main Dashboard"
        )
    active = st.session_state["active_report_page"]
    section = st.session_state["active_dashboard_section"]
    with st.sidebar:
        st.markdown('<div class="workspace-title">PARENT PORTAL &amp;<br>SPROUT AI</div>', unsafe_allow_html=True)
        st.markdown('<div class="nav-group nav-group-first">DASHBOARD SECTION</div>', unsafe_allow_html=True)
        for label, icon in [("Main Dashboard", "▦"), ("Beta Testing", "◫")]:
            st.button(
                f"{icon}  {label}", key=f"nav_section_{label}", width="stretch",
                type="primary" if label == section else "secondary",
                on_click=_set_active_section, args=(label,),
            )
        if section == "Main Dashboard":
            st.markdown('<div class="nav-group">REPORT PAGES</div>', unsafe_allow_html=True)
            for title, views in REPORT_PAGES.items():
                default_view = next(iter(views.values()))
                st.button(
                    title, key=f"nav_report_{default_view}", width="stretch",
                    type="primary" if title == REPORT_FOR_VIEW[active] else "secondary",
                    on_click=_set_active_page, args=(default_view,),
                )
        else:
            st.caption("Two-page synthetic analytics visual proposal")
        st.divider()
        st.caption("Synthetic prototype · No production data")
    page = st.session_state["active_report_page"]
    return section, page


def render_portal_usage_section(
    events: pd.DataFrame, granularity: str, *, show_funnel: bool = False,
) -> None:
    """Render proposed Parent Portal usage views from the bundled demo GA export."""
    _section_intro("Reach Summary", "How many synthetic users reached the portal and how engagement changed over time.")
    if events.empty:
        _show_missing("Parent Portal event data could not be loaded.")
        return

    values = portal_summary(events)
    cards = st.container(key="portal_metrics").columns(5)
    items = [
        ("Unique PP users", _format_count(values["unique_users"]), "Distinct anonymised demo users in the selected period."),
        ("First-time users", _format_count(values["first_time_users"]), "Users with a recorded first-login flag in the selected period."),
        ("Returning users", _format_count(values["returning_users"]), "Selected-period users without a recorded first-login flag."),
        ("Page views", _format_count(values["page_views"]), "Tracked Parent Portal and Sprout page-view events."),
        ("Average engagement per session", f"{values['average_engagement_seconds']:.1f}s", "Total tracked engagement seconds divided by distinct GA sessions; validate against the final GA definition."),
    ]
    for card, (label, value, help_text) in zip(cards, items):
        card.metric(label, value, help=help_text)

    trend = aggregate_portal_usage(events, granularity)
    mix = portal_user_mix(events)
    trend_col, mix_col = st.container(key="portal_trends").columns([7, 3], gap="medium")
    with trend_col:
        with _chart_card(
            f"{granularity} usage trend",
            "Compare reach and page-view activity over the selected period.",
            key="portal_usage_trend",
        ):
            mode = st.segmented_control(
                "Usage measure",
                ["Both", "Unique users", "Page views"],
                default="Both", key="portal_usage_mode", label_visibility="collapsed",
            )
            if not trend.empty:
                figure = go.Figure()
                for label, column, color in [
                    ("Unique users", "unique_users", "#167C80"),
                    ("Page views", "page_views", "#4F7FA3"),
                ]:
                    if mode in ("Both", label):
                        figure.add_scatter(
                            x=trend["period"], y=trend[column], name=label,
                            mode="lines+markers", line=dict(width=2.5, color=color), marker=dict(size=6),
                        )
                figure.update_layout(
                    height=155, hovermode="x unified", xaxis_title=granularity, yaxis_title="Count",
                    legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
                    margin=dict(l=5, r=10, t=42, b=30),
                )
                figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero")
                _plotly_chart(figure, selection_key="portal_chart_period", category_axis="x")
                _chart_caption(f"Unique users are deduplicated within each {granularity.lower()} and must not be added across periods.")
            else:
                _show_missing("Portal usage trend could not be calculated.")
    with mix_col:
        with _chart_card(
            "New vs returning users", "Selected-period audience mix.",
            key="audience_mix",
        ):
            _render_audience_mix(mix)
            _chart_caption("Uses the synthetic first-login flag; the production GA definition remains to be validated.")

    _section_intro("Engagement & Access Patterns", "When parents use the portal and how they progress into Sprout AI.")
    pattern_container = st.container(key="portal_patterns")
    if show_funnel:
        heatmap_col, funnel_col = pattern_container.columns([6.5, 3.5], gap="medium")
    else:
        heatmap_col, funnel_col = pattern_container, None
    with heatmap_col:
        with _chart_card(
            "Parent Portal page views by weekday and hour",
            "Recorded page-view events are converted from UTC to Singapore Time before grouping.",
            key="portal_activity_pattern",
        ):
            activity_view = st.segmented_control(
                "Activity view", ["Heatmap", "Hourly trend"], default="Heatmap",
                key="portal_activity_view", label_visibility="collapsed",
            )
            heatmap = portal_activity_heatmap(events)
            if activity_view == "Hourly trend":
                hourly = heatmap.sum(axis=0, min_count=1).rename_axis("hour").reset_index(name="page_views")
                figure = px.bar(
                    hourly, x="hour", y="page_views", text="page_views",
                    labels={"hour": "Hour of day (SGT)", "page_views": "Page views"},
                    color_discrete_sequence=["#167C80"],
                )
                figure.update_traces(texttemplate="%{text:.0f}", textposition="outside", cliponaxis=False)
                figure.update_xaxes(tickmode="array", tickvals=list(range(24)), ticktext=[f"{h:02d}" for h in range(24)])
                figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero")
                figure.update_layout(height=155, margin=dict(l=5, r=10, t=20, b=28))
            else:
                recorded_values = heatmap.stack()
                maximum = float(recorded_values.max()) if not recorded_values.empty else 0
                figure = go.Figure(go.Heatmap(
                    z=heatmap.values, x=list(range(24)), y=heatmap.index.tolist(),
                    zmin=0, zmax=max(maximum, 1),
                    colorscale=[[0, "#F1F3F4"], [.01, "#DCEDEE"], [.4, "#79AFB2"], [1, "#0D666B"]],
                    colorbar=dict(title="Page views", thickness=12, len=1, nticks=3),
                    customdata=heatmap.values,
                    hovertemplate="%{y}, %{x}:00 SGT<br>%{customdata:.0f} page views<extra></extra>",
                    xgap=1, ygap=1,
                ))
                if heatmap.isna().any().any():
                    missing = heatmap.isna().astype(float).where(heatmap.isna())
                    figure.add_trace(go.Heatmap(
                        z=missing.values, x=list(range(24)), y=heatmap.index.tolist(),
                        zmin=0, zmax=1, colorscale=[[0, "#F1DDC7"], [1, "#F1DDC7"]],
                        showscale=False, xgap=1, ygap=1,
                        hovertemplate="%{y}, %{x}:00 SGT<br>Missing or unavailable data<extra></extra>",
                    ))
                annotations = []
                for row_index, weekday in enumerate(heatmap.index):
                    for hour, value in enumerate(heatmap.loc[weekday]):
                        if pd.notna(value) and value > 0:
                            annotations.append(dict(
                                x=hour, y=weekday, text=f"<b>{int(value)}</b>" if value == maximum else str(int(value)),
                                showarrow=False, font=dict(size=10, color="white" if value >= maximum * .5 else "#234247"),
                            ))
                figure.update_layout(
                    height=180, annotations=annotations,
                    xaxis=dict(title="Hour of day (SGT)", tickmode="array", tickvals=list(range(24)),
                               ticktext=[f"{h:02d}" for h in range(24)], tickfont=dict(size=10)),
                    yaxis=dict(title="", autorange="reversed", tickmode="array",
                               tickvals=heatmap.index.tolist()),
                    margin=dict(l=5, r=10, t=5, b=32),
                    shapes=[dict(type="line", x0=x, x1=x, y0=-.5, y1=6.5, line=dict(color="#AAB6B8", width=1.2)) for x in [5.5, 11.5, 17.5]],
                )
            _plotly_chart(figure)
            invalid_timestamps = int(heatmap.attrs.get("invalid_timestamp_count", 0))
            missing_note = (
                "Amber cells indicate missing or unavailable data. "
                if heatmap.isna().any().any() else
                "No weekday-hour cells are missing in this selection. "
            )
            invalid_note = (
                f"{invalid_timestamps} page-view record(s) with invalid timestamps were excluded. "
                if invalid_timestamps else ""
            )
            _chart_caption(
                "Neutral pale cells are recorded zero page views; they are not login counts or unique users. "
                + missing_note + invalid_note + "Hover for exact SGT values."
            )
    if funnel_col is not None:
      with funnel_col:
        with _chart_card(
            "User engagement funnel",
            "How many distinct users progress from portal use to a message.",
            key="portal_funnel",
        ):
            funnel = engagement_funnel(events)
            if not funnel.empty:
                figure = go.Figure(go.Funnel(
                    y=funnel["stage"], x=funnel["users"],
                    textinfo="value+percent initial", marker=dict(color=["#B8D5D7", "#5F9EA2", "#167C80"]),
                ))
                figure.update_layout(height=300, margin=dict(l=10, r=10, t=20, b=5))
                _plotly_chart(figure)
                _chart_caption("All stages use distinct synthetic users; percentages use Parent Portal users as the denominator.")
            else:
                _show_missing("The proposed engagement funnel could not be calculated.")

    _section_intro(
        "Tracked Portal Interactions",
        "Which synthetic Parent Portal actions were recorded in the bundled event export.",
    )
    action_col, pillar_col = st.container(key="portal_actions").columns([6, 4], gap="medium")
    with action_col:
        with _chart_card(
            "CTA and journey actions", "Tracked action events in the current selection.",
            key="portal_action_events",
        ):
            action_labels = {
                "child_card_select": "Select child profile",
                "view_health_plan": "View Health Plan",
                "view_personalised_recommendations": "View recommendations",
                "complete_lq": "Complete lifestyle questionnaire",
                "resource_card_click": "Open resource card",
            }
            actions = (
                events.loc[events.get("event_name", pd.Series(index=events.index)).isin(action_labels)]
                .groupby("event_name").size().rename("clicks").reset_index()
            )
            if not actions.empty:
                actions["action"] = actions["event_name"].map(action_labels)
                actions = actions.sort_values("clicks")
                figure = px.bar(
                    actions, x="clicks", y="action", orientation="h", text="clicks",
                    labels={"clicks": "Tracked actions", "action": ""},
                    color_discrete_sequence=["#167C80"],
                )
                figure.update_traces(textposition="outside", cliponaxis=False)
                figure.update_xaxes(range=[0, max(actions["clicks"].max() * 1.2, 1)], gridcolor="#E9EEEE")
                figure.update_yaxes(tickmode="array", tickvals=actions["action"].tolist(), tickfont=dict(size=10))
                figure.update_layout(height=125, margin=dict(l=5, r=35, t=5, b=24))
                _plotly_chart(figure)
                _chart_caption("Actions use explicit synthetic event names; they are not inferred from page views.")
            else:
                _show_missing("Tracked portal actions could not be calculated.")
    with pillar_col:
        with _chart_card(
            "Resource-card clicks by pillar", "Recorded resource clicks grouped by synthetic content pillar.",
            key="portal_resource_pillars",
        ):
            resource_mask = events.get("event_name", pd.Series(index=events.index)).eq("resource_card_click")
            resource = events.loc[resource_mask].copy()
            if not resource.empty and "content_pillar" in resource:
                pillars = (
                    resource["content_pillar"].fillna("Unclassified").value_counts()
                    .rename_axis("pillar").reset_index(name="clicks").sort_values("clicks")
                )
                figure = px.bar(
                    pillars, x="clicks", y="pillar", orientation="h", text="clicks",
                    labels={"clicks": "Clicks", "pillar": ""}, color_discrete_sequence=["#4F7FA3"],
                )
                figure.update_traces(textposition="outside", cliponaxis=False)
                figure.update_layout(height=125, margin=dict(l=5, r=35, t=5, b=24))
                figure.update_xaxes(gridcolor="#E9EEEE", rangemode="tozero")
                _plotly_chart(figure)
            else:
                _show_missing("Resource-pillar data could not be loaded.")

    with report_detail("Metrics awaiting source validation") as opened:
        if opened:
            st.dataframe(pd.DataFrame([
                {"Metric": "Usage by access channel", "Status": "Requires Validation", "Reason": "No verified access-channel field is present; device category is not used as a substitute."},
                {"Metric": "Scroll depth", "Status": "Requires Validation", "Reason": "No eligible scroll event or threshold is present in the bundled synthetic export."},
            ]), hide_index=True, width="stretch")


def render_engagement_page(
    tables: dict[str, pd.DataFrame], filters: dict[str, object], *, view: str = "journey",
) -> None:
    daily = tables["engagement_daily"]
    ga_events = tables["cleaned_ga_events"]
    environment = str(filters["environment"])
    dates = filters["date_range"]
    granularity = str(filters["granularity"])
    filtered = _filter(daily, environment=environment, date_range=dates, date_column="event_date")
    filtered_events = filter_extension_rows(
        ga_events, environment=environment, date_range=dates, date_column="event_timestamp",
    )
    if view == "portal":
        render_portal_usage_section(filtered_events, granularity)
        return
    _section_intro("Parent Portal to Sprout Funnel", "How distinct synthetic users progress from portal use to a user message.")
    funnel = engagement_funnel(filtered_events)
    with _chart_card("User engagement funnel", "All stages use distinct synthetic users.", key="journey_funnel"):
        if not funnel.empty:
            figure = go.Figure(go.Funnel(
                y=funnel["stage"], x=funnel["users"], textinfo="value+percent initial",
                marker=dict(color=["#B8D5D7", "#5F9EA2", "#167C80"]),
            ))
            figure.update_layout(height=255, margin=dict(l=10, r=10, t=15, b=5))
            _plotly_chart(figure)
            _chart_caption("Percentages use synthetic Parent Portal users as the denominator; identity linkage requires production validation.")
        else:
            _show_missing("The proposed engagement funnel could not be calculated.")
    values = _engagement_values(filtered, daily, tables["engagement_kpis"])
    routes = entry_point_performance(filtered_events)
    if routes.empty:
        routes = tables["entry_point_effectiveness"]
    route_options = _values([routes], "entry_point")
    if route_label := st.session_state.pop("entry_chart_label", None):
        st.session_state["engagement_entry_points"] = [
            option for option in route_options if _human_label(option) == route_label
        ]
    selected_routes = st.session_state.get("engagement_entry_points", [])
    if selected_routes and {"entry_point", "session_id"}.issubset(filtered_events.columns):
        route_events = _filter(filtered_events, entry_points=selected_routes)
        entry_flags = route_events.get("chat_entry_event_flag", pd.Series(False, index=route_events.index))
        active_flags = route_events.get("chat_message_event_flag", pd.Series(False, index=route_events.index))
        entries = route_events.loc[entry_flags.astype(str).str.lower().isin(["true", "1", "yes"]), "session_id"].nunique()
        active = route_events.loc[active_flags.astype(str).str.lower().isin(["true", "1", "yes"]), "session_id"].nunique()
        values.update(entries=entries, active=active, activation=_safe_rate(active, entries))
    _section_intro("Sprout Conversation Journey", "How portal sessions progress from entry to active conversation.")
    journey = st.container(key="journey_metrics")
    conversion_group, activity_group = journey.columns([3, 2], gap="medium")
    with conversion_group, st.container(key="journey_conversion"):
        st.markdown('<div class="metric-group-label">Conversion journey</div>', unsafe_allow_html=True)
        conversion_cards = st.columns(3)
        for card, label, value, help_text in zip(conversion_cards, [
            "Entered Sprout AI", "Conversations Started", "Conversion Rate",
        ], [
            _format_count(values["entries"]), _format_count(values["active"]),
            _format_rate(values["activation"]),
        ], [
            "Distinct sessions reaching the chat experience.",
            "Distinct entered sessions sending at least one user message.",
            "Conversations started divided by sessions that entered Sprout AI.",
        ]):
            card.metric(label, value, help=help_text)
    with activity_group, st.container(key="journey_activity"):
        st.markdown('<div class="metric-group-label">Conversation activity</div>', unsafe_allow_html=True)
        activity_cards = st.columns(2)
        for card, label, value, help_text in zip(activity_cards, [
            "Messages Sent", "Messages per Conversation",
        ], [
            _format_count(values["messages"]), _format_number(values["depth"]),
        ], [
            "Tracked user-message events; this is activity volume, not another funnel stage.",
            "User messages divided by active conversation sessions; this is an average, not a funnel stage.",
        ]):
            card.metric(label, value, help=help_text)
    _section_intro(f"Conversation Activity by {granularity}", "All entry routes. The daily activity source has no entry-route field.")
    chart, notes = st.container(key="activity_section").columns([7, 3], gap="medium")
    with chart:
        with _chart_card(
            "Conversation activity trend",
            "Toggle between both measures or focus on a single series.",
            key="conversation_activity",
        ):
            mode = st.segmented_control("Trend measure", ["Both", "Started conversations", "User messages sent"],
                                        default="Both", key="engagement_trend_mode", label_visibility="collapsed")
            if not filtered.empty and "event_date" in filtered:
                trend = aggregate_engagement(filtered, granularity).rename(columns={"period": "event_date"})
                _plotly_chart(engagement_trend_figure(trend, mode or "Both"))
            else:
                trend = pd.DataFrame()
                _show_missing("Activity data could not be loaded.")
    with notes:
        with _summary_card("Activity summary", key="conversation_activity_summary"):
            if not trend.empty:
                _summary_item("Recorded period", f"{len(trend)} {granularity.lower()} periods")
                for field, label in [("active_chat_sessions", "Peak started conversations"), ("chat_messages_sent", "Peak user messages")]:
                    if field in trend:
                        _summary_item(label, _format_count(trend[field].max()))
                if "active_chat_sessions" in trend:
                    peak = trend.sort_values(["active_chat_sessions", "event_date"], ascending=[False, True]).iloc[0]
                    _summary_item("Most active date · conversation starts", str(peak["event_date"])[:10])
                _chart_caption("Peaks describe recorded usage; release timing and entry routes may help explain changes.")

    _section_intro("How Parents Enter Sprout AI", "Compare usage and entry-to-conversation conversion across access routes.")
    entry = routes
    chart, notes = st.container(key="entry_section").columns([7, 3], gap="medium")
    with chart:
        with _chart_card(
            "Entry-point performance",
            "Entered sessions and started conversations by access route.",
            key="entry_performance",
        ):
            with st.popover("Entry-point filter"):
                st.multiselect("Entry point", route_options, format_func=_human_label, key="engagement_entry_points")
            required = {"entry_point", "entry_sessions", "active_chat_sessions", "activation_rate"}
            if not entry.empty and required.issubset(entry):
                entry = entry.sort_values("entry_sessions").copy()
                entry["Entry point"] = entry["entry_point"].map(_human_label)
                fig = go.Figure()
                for field, label, color in [("entry_sessions", "Entered Sprout AI", "#A7C8CA"),
                                            ("active_chat_sessions", "Started a conversation", "#167C80")]:
                    fig.add_bar(y=entry["Entry point"], x=entry[field], orientation="h", name=label,
                                marker_color=color, text=entry[field], textposition="auto", textangle=0,
                                customdata=entry[["entry_point", "activation_rate"]].to_numpy(),
                                hovertemplate="%{y}<br>" + label + ": %{x}<br>Entry-to-conversation conversion: %{customdata[1]:.1%}<extra></extra>")
                fig.update_layout(height=260, barmode="group", xaxis_title="Sessions",
                                  legend=dict(orientation="h", y=1.02, yanchor="bottom"),
                                  margin=dict(l=5, r=10, t=58, b=28))
                fig.update_xaxes(gridcolor="#E9EEEE")
                _plotly_chart(fig, selection_key="entry_chart_label")
            else:
                _show_missing("Entry-point data could not be loaded.")
    with notes:
        entry = _filter(entry, entry_points=selected_routes)
        with _summary_card("Entry-point summary", key="entry_summary"):
            if not entry.empty and required.issubset(entry):
                for label, field, highest in [("Highest entry volume","entry_sessions",True),
                                              ("Highest conversion","activation_rate",True),
                                              ("Lowest conversion","activation_rate",False)]:
                    ordered = entry.dropna(subset=[field]).sort_values([field,"entry_point"], ascending=[not highest,True])
                    if ordered.empty:
                        continue
                    row = ordered.iloc[0]
                    suffix = f" · {row[field]:.1%}" if field == "activation_rate" else f" · {int(row[field])} sessions"
                    note = (f"{int(row['active_chat_sessions'])} of {int(row['entry_sessions'])} entered sessions started a conversation."
                            if label == "Lowest conversion" else "")
                    _summary_item(label, _human_label(row["entry_point"]) + suffix, note=note)
                _chart_caption("Different routes can reflect different visitor intentions. Ties use alphabetical order.")


def render_parent_needs_page(tables: dict[str, pd.DataFrame], filters: dict[str, object]) -> None:
    environment = str(filters["environment"])
    dates = filters["date_range"]
    granularity = str(filters["granularity"])
    conversations = filter_extension_rows(
        tables["cleaned_conversations"], environment=environment,
        date_range=dates, date_column="timestamp",
    )
    if not conversations.empty and "primary_topic" in conversations:
        summary = (
            conversations["primary_topic"].fillna("Unclassified").value_counts()
            .rename_axis("primary_topic").reset_index(name="query_count")
        )
    else:
        summary = _filter(tables["topic_summary"], environment=environment)
    repeated = _filter(tables["repeated_question_clusters"], environment=environment)
    valid_repeated = not repeated.empty and {"representative_question","number_of_similar_questions"}.issubset(repeated)
    if valid_repeated:
        repeated = repeated.sort_values("number_of_similar_questions", ascending=False)
    _section_intro("Main Topics & Parent Needs", "What parents ask about most in the current synthetic selection.")
    chart = st.container(key="needs_top")
    with chart:
        with _chart_card(
            "Topic distribution",
            "Questions ranked by volume in the current filter selection.",
            key="topic_distribution",
        ):
            if not summary.empty and {"primary_topic","query_count"}.issubset(summary):
                # Aggregate environments before ranking the complete current selection.
                summary = summary.groupby("primary_topic", as_index=False)["query_count"].sum()
                summary["percentage_of_queries"] = summary["query_count"] / summary["query_count"].sum()
                top = summary.sort_values("query_count").tail(10).copy()
                top["Share label"] = top.apply(lambda r: f"{int(r['query_count'])} · {r['percentage_of_queries']:.1%}", axis=1)
                figure = px.bar(top, x="query_count", y="primary_topic", orientation="h", text="Share label",
                    labels={"query_count":"Question count", "primary_topic":"Question Category"}, color_discrete_sequence=["#167C80"])
                figure.update_traces(textposition="outside", cliponaxis=False)
                figure.update_xaxes(range=[0, top["query_count"].max()*1.28], gridcolor="#E9EEEE")
                figure.update_layout(height=max(260, min(360, 28*len(top)+60)), margin=dict(l=5,r=35,t=10,b=10))
                _plotly_chart(figure, selection_key="needs_trend_topic")
                _chart_caption("Counts and shares use questions in the current global filter selection.")
            else:
                _show_missing("Question Category data could not be loaded.")
    _section_intro(f"Parent Needs Trend by {granularity}", "How selected question categories change over time.")
    chart, notes = st.container(key="needs_trend").columns([6, 4], gap="medium")
    with chart:
        with _chart_card(
            "Question volume trend",
            "Choose the leading topics or one category for a focused view.",
            key="question_volume_trend",
        ):
            choice = st.selectbox("Topic trend", ["Top 3 topics", *_values([summary], "primary_topic")], key="needs_trend_topic", label_visibility="collapsed")
            selected = summary.nlargest(3, "query_count")["primary_topic"].tolist() if choice == "Top 3 topics" and "query_count" in summary else [choice]
            if not conversations.empty and {"timestamp", "primary_topic"}.issubset(conversations):
                trend = aggregate_topic_trend(conversations, selected, granularity)
                figure = go.Figure()
                colors = ["#167C80", "#B66832", "#6653A1"]
                date_hover = "%b %Y" if granularity == "Month" else "%d %b %Y"
                for topic, color in zip(selected, colors):
                    topic_trend = trend.loc[trend["primary_topic"].eq(topic)]
                    figure.add_scatter(
                        x=topic_trend["period"], y=topic_trend["query_count"],
                        name=topic, mode="lines+markers", connectgaps=False,
                        line=dict(width=2.3, color=color), marker=dict(size=6),
                        hovertemplate=(
                            f"{html.escape(topic)}<br>%{{x|{date_hover}}}<br>"
                            "%{y:.0f} questions<extra></extra>"
                        ),
                    )
                missing_periods = (
                    trend.loc[trend["period_status"].eq("No records"), "period"]
                    .drop_duplicates().sort_values()
                )
                if not missing_periods.empty:
                    figure.add_scatter(
                        x=missing_periods, y=[0] * len(missing_periods), name="No records",
                        mode="markers", marker=dict(symbol="x", size=8, color="#929A9E"),
                        hovertemplate=f"%{{x|{date_hover}}}<br>No conversation records<extra></extra>",
                    )
                periods = sorted(pd.to_datetime(trend["period"].dropna().unique()))
                label_periods = periods
                if granularity == "Week" and len(periods) > 5:
                    step = max(1, (len(periods) - 1 + 2) // 3)
                    label_periods = periods[::step]
                    if label_periods[-1] != periods[-1]:
                        label_periods.append(periods[-1])
                if granularity == "Month":
                    figure.update_xaxes(
                        tickmode="array", tickvals=periods,
                        ticktext=[pd.Timestamp(period).strftime("%b %Y") for period in periods],
                        title="Month",
                    )
                elif granularity == "Week":
                    figure.update_xaxes(
                        tickmode="array", tickvals=label_periods,
                        ticktext=[pd.Timestamp(period).strftime("%d %b") for period in label_periods],
                        title="Week starting Monday",
                    )
                else:
                    figure.update_xaxes(tickformat="%d %b", nticks=4, title="Date")
                figure.update_xaxes(tickangle=0, automargin=True)
                figure.update_yaxes(title="Questions", gridcolor="#E9EEEE", rangemode="tozero", dtick=1)
                figure.update_layout(
                    height=365, legend=dict(orientation="h", y=1.02, yanchor="bottom"),
                    legend_title_text="", margin=dict(l=5, r=10, t=105, b=38), hovermode="x unified",
                )
                _plotly_chart(figure)
                _chart_caption(
                    "A zero means the category had no questions in a period covered by other conversation records. "
                    "A gap and × marker mean the entire period has no conversation records; values are not interpolated."
                )
            else:
                trend = pd.DataFrame()
                _show_missing("Question trend data could not be loaded.")
    with notes:
        with _summary_card("Trend summary", key="question_trend_summary"):
            _summary_item("Current selection", choice)
            if not trend.empty:
                recorded_trend = trend.loc[trend["period_status"].eq("Recorded")].copy()
                periods = sorted(recorded_trend["period"].unique())
                latest = recorded_trend.loc[recorded_trend["period"].eq(periods[-1])]
                leader = latest.sort_values(["query_count","primary_topic"], ascending=[False,True]).iloc[0]
                _summary_item("Highest recent volume", f"{leader['primary_topic']} · {int(leader['query_count'])}",
                              note=f"Latest recorded {granularity.lower()}: {str(periods[-1])[:10]}")
                if len(periods)>1:
                    pivot = recorded_trend.pivot(index="period", columns="primary_topic", values="query_count")
                    delta = (pivot.loc[periods[-1]] - pivot.loc[periods[-2]]).sort_values(ascending=False)
                    if delta.iloc[0]>0:
                        _summary_item("Largest recent increase", f"{delta.index[0]} · +{int(delta.iloc[0])} questions")
                    else:
                        _summary_item("Recent change", "No selected category increased")
                    _chart_caption(f"Comparison uses the last two recorded {granularity.lower()} periods; these are descriptive counts, not a significance test.")
    matrix = tables["feedback_reason_matrix"]
    if not matrix.empty:
        with report_detail("Illustrative reviewed issues by topic") as opened:
            if opened:
                st.caption(
                    "Synthetic negative-feedback cases by parent-need topic and selected issue type. "
                    "This is a reviewed-case example, not a population failure rate."
                )
                selected_topic = st.session_state.get("needs_trend_topic", "Top 3 topics")
                scoped_matrix = matrix if selected_topic == "Top 3 topics" else matrix.loc[
                    matrix["question_category"].eq(selected_topic)
                ]
                _render_feedback_reason_matrix(scoped_matrix)
    features = _filter(tables["feature_interest_summary"], environment=environment)
    if not features.empty and {"related_feature","query_count"}.issubset(features):
        with report_detail("Additional analysis") as opened:
            if opened:
                st.markdown("#### Questions in the selected topic")
                selected_topic = st.session_state.get("needs_trend_topic", "Top 3 topics")
                selected_questions = conversations if selected_topic == "Top 3 topics" else conversations.loc[
                    conversations["primary_topic"].eq(selected_topic)
                ]
                _display_table(
                    selected_questions, ["timestamp", "primary_topic", "user_query"],
                    {"timestamp": "Date", "primary_topic": "Topic", "user_query": "Parent question"},
                    height=250,
                )
                st.markdown("#### Related Parent Portal feature interest")
                st.caption("Small feature counts are exploratory and do not establish importance.")
                _display_table(features, ["related_feature","query_count"], {"related_feature":"Related feature","query_count":"Questions"})


def render_repeated_questions_page(
    tables: dict[str, pd.DataFrame], filters: dict[str, object],
) -> None:
    """Render recurring-question clusters as a focused, non-duplicated page."""
    repeated = _filter(
        tables["repeated_question_clusters"], environment=str(filters["environment"]),
    )
    topic = st.session_state.get("needs_trend_topic", "Top 3 topics")
    if topic != "Top 3 topics" and "primary_topic" in repeated:
        repeated = repeated.loc[repeated["primary_topic"].eq(topic)]
    required = {"representative_question", "number_of_similar_questions"}
    if repeated.empty or not required.issubset(repeated):
        _show_missing("Repeated-question data could not be loaded.")
        return
    repeated = repeated.sort_values("number_of_similar_questions", ascending=False).reset_index(drop=True)
    total_variants = int(pd.to_numeric(repeated["number_of_similar_questions"], errors="coerce").fillna(0).sum())
    cards = st.container(key="repeated_metrics").columns(3)
    cards[0].metric("Repeated-question clusters", f"{len(repeated):,}", help="Groups of similar synthetic questions identified by the existing analysis logic.")
    cards[1].metric("Similar question variants", f"{total_variants:,}", help="Total questions represented across the displayed clusters.")
    cards[2].metric("Largest cluster", f"{int(repeated['number_of_similar_questions'].max()):,}", help="Questions in the largest synthetic similarity cluster.")
    _section_intro("Repeated or Rephrased Questions", "Recurring needs that may warrant clearer content, prompts, or support.")
    chart, detail = st.container(key="repeated_analysis").columns([6, 4], gap="medium")
    with chart:
        with _chart_card("Largest repeated-question clusters", "Ranked by the number of similar synthetic questions.", key="repeated_clusters"):
            top = repeated.head(10).sort_values("number_of_similar_questions")
            figure = px.bar(
                top, x="number_of_similar_questions", y="representative_question",
                orientation="h", text="number_of_similar_questions",
                labels={"number_of_similar_questions": "Similar questions", "representative_question": ""},
                color_discrete_sequence=["#167C80"],
            )
            figure.update_traces(textposition="outside", cliponaxis=False)
            figure.update_layout(height=max(300, 42 * len(top)), margin=dict(l=5, r=35, t=10, b=5))
            figure.update_xaxes(gridcolor="#E9EEEE", rangemode="tozero")
            _plotly_chart(figure, selection_key="repeated_selected")
    with detail:
        selected_cluster = st.selectbox(
            "Question cluster", ["All clusters", *repeated["representative_question"].drop_duplicates()],
            key="repeated_selected",
        )
        cluster_rows = repeated.loc[repeated["representative_question"].eq(selected_cluster)]
        review_rows = cluster_rows if not cluster_rows.empty else repeated.head(4)
        example_columns = [column for column in repeated if column.startswith("example_question_")]
        with st.container(height=130 if _integrated_page.get() else "content", border=True, key="chart_card_repeated_cluster_review"):
            for _, row in review_rows.iterrows():
                _grouped_item(
                    row["representative_question"],
                    f"{row.get('primary_topic', 'Unclassified')} · {int(row['number_of_similar_questions'])} similar questions",
                )
                if not cluster_rows.empty:
                    variants = dict.fromkeys(str(row[col]) for col in example_columns if pd.notna(row[col]))
                    for variant in variants:
                        st.write(variant)
    with report_detail("View all clusters and example phrasings") as opened:
        if opened:
            _display_table(repeated, ["representative_question", "primary_topic", "number_of_similar_questions"], {
                "representative_question": "Representative question", "primary_topic": "Question Category",
                "number_of_similar_questions": "Similar questions",
            }, height=140)
            example_columns = [column for column in repeated if column.startswith("example_question_")]
            if example_columns:
                st.markdown("#### Example phrasings")
                for _, row in repeated.head(8).iterrows():
                    phrases = dict.fromkeys(str(row[column]) for column in example_columns if pd.notna(row[column]))
                    _grouped_item(row["representative_question"], "\n".join(phrases))


def _feature_interest_is_sufficient(features: pd.DataFrame) -> bool:
    if features.empty or not {"query_count", "related_feature"}.issubset(features.columns):
        return False
    counts = pd.to_numeric(features["query_count"], errors="coerce").fillna(0)
    return bool(
        counts.sum() >= FEATURE_INTEREST_MIN_QUERIES
        and counts.ge(FEATURE_INTEREST_MIN_QUERIES_PER_FEATURE).sum()
        >= FEATURE_INTEREST_MIN_ESTABLISHED_FEATURES
    )


def _quality_filters(priority: pd.DataFrame) -> dict:
    environments = _values([priority], "beta_or_production")
    if len(environments) <= 1:
        return {"environment": environments[0] if environments else "All"}
    with st.popover("Filter environment"):
        environment = st.selectbox(
            "Environment", ["All", *environments], key="quality_environment",
        )
    return {"environment": environment}


def feedback_overview_counts(feedback: pd.DataFrame) -> dict[str, float]:
    """Calculate the GA feedback mix with all submissions as denominator."""
    if feedback.empty or not {"feedback_type", "feedback_count"}.issubset(feedback.columns):
        return {"total": 0, "positive": 0, "negative": 0, "general": 0, "negative_share": 0}
    labels = feedback["feedback_type"].fillna("unknown").astype(str).str.strip().str.lower()
    counts = pd.to_numeric(feedback["feedback_count"], errors="coerce").fillna(0)
    grouped = counts.groupby(labels).sum()
    total = float(counts.sum())
    negative = float(grouped.get("negative", 0))
    return {
        "total": total,
        "positive": float(grouped.get("positive", 0)),
        "negative": negative,
        "general": float(grouped.get("general", 0)),
        "negative_share": negative / total if total else 0,
    }


def negative_feedback_by_topic(priority: pd.DataFrame) -> pd.DataFrame:
    """Return visible topic feedback counts, denominators, rates, and evidence status."""
    required = {"primary_topic", "feedback_observations", "negative_feedback_rate"}
    if priority.empty or not required.issubset(priority.columns):
        return pd.DataFrame()
    output = priority.copy()
    output["total_feedback_count"] = pd.to_numeric(
        output["feedback_observations"], errors="coerce"
    ).fillna(0).astype(int)
    rates = pd.to_numeric(output["negative_feedback_rate"], errors="coerce")
    output["negative_feedback_count"] = (
        rates.fillna(0) * output["total_feedback_count"]
    ).round().astype(int)
    output["negative_feedback_share"] = rates
    minimum = pd.to_numeric(
        output.get("minimum_quality_observations", 5), errors="coerce"
    )
    if not isinstance(minimum, pd.Series):
        minimum = pd.Series(float(minimum), index=output.index)
    output["evidence_note"] = "Sufficient for configured rate comparison"
    output.loc[
        output["total_feedback_count"].lt(minimum.fillna(5)), "evidence_note"
    ] = "Insufficient evidence for a conclusion — continue monitoring."
    output = output.loc[output["total_feedback_count"].gt(0)].copy()
    output["negative_feedback_evidence"] = output.apply(
        lambda row: (
            f"{row['negative_feedback_count']} of {row['total_feedback_count']} negative "
            f"({_format_rate(row['negative_feedback_share'])})"
        ),
        axis=1,
    )
    return output


def _is_true(value: object) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes"}


def _count_from_rate(row: pd.Series, rate: str, denominator: str) -> tuple[int, int]:
    total = pd.to_numeric(pd.Series([row.get(denominator)]), errors="coerce").fillna(0).iloc[0]
    value = pd.to_numeric(pd.Series([row.get(rate)]), errors="coerce").fillna(0).iloc[0]
    return int(round(value * total)), int(total)


def _priority_explanation(row: pd.Series) -> tuple[str, str, str]:
    unsuccessful, success_total = _count_from_rate(row, "unsuccessful_rate", "success_observations")
    negative, feedback_total = _count_from_rate(row, "negative_feedback_rate", "feedback_observations")
    evidence = (
        f"{int(row.get('query_count', 0))} questions; "
        f"{unsuccessful} of {success_total} evaluated responses unsuccessful; "
        f"{negative} of {feedback_total} feedback submissions negative."
    )
    if _is_true(row.get("insufficient_quality_evidence_flag")):
        reason = (
            "Meaningful question demand, but insufficient evidence for a conclusion — continue monitoring."
            if _is_true(row.get("high_demand_flag"))
            else "Insufficient evidence for a conclusion — continue monitoring."
        )
        next_step = "Collect more evaluated responses and feedback before drawing a conclusion."
    else:
        reasons = []
        if _is_true(row.get("high_demand_flag")):
            reasons.append("meaningful question demand")
        if _is_true(row.get("unsuccessful_review_flag")):
            reasons.append(f"{unsuccessful} of {success_total} evaluated responses were unsuccessful")
        if _is_true(row.get("negative_feedback_review_flag")):
            reasons.append(f"{negative} of {feedback_total} feedback submissions were negative")
        reason = "; combined with ".join(reasons) if reasons else "No configured demand or response-quality review threshold was met."
        if unsuccessful and negative:
            next_step = "Review both unsuccessful-response and negative-feedback cases to identify the underlying issue."
        elif unsuccessful:
            next_step = "Review unsuccessful cases for knowledge coverage, retrieval, clarity, or another cause."
        elif negative:
            next_step = "Review the negative-feedback cases to understand the reason for dissatisfaction."
        elif _is_true(row.get("high_demand_flag")):
            next_step = "Maintain coverage for this common need and continue monitoring response evidence."
        else:
            next_step = "Continue monitoring."
    return evidence, reason[0].upper() + reason[1:], next_step


def _negative_feedback_cases(
    conversations: pd.DataFrame,
    *,
    environment: str,
    topics: list[str] | None = None,
) -> pd.DataFrame:
    cases = _filter(conversations, environment=environment, topics=topics)
    feedback_column = (
        "user_feedback" if "user_feedback" in cases
        else "feedback_type" if "feedback_type" in cases else None
    )
    if feedback_column is None:
        return pd.DataFrame()
    return cases.loc[
        cases[feedback_column].astype(str).str.strip().str.lower().eq("negative")
    ].reset_index(drop=True)


def affected_question_categories(
    submissions: pd.DataFrame, reason: str,
) -> pd.DataFrame:
    """Rank question categories by negative submissions selecting a reason."""
    columns = [
        "Question Category", "Cases", "Category Negative Cases", "Share",
        "Count / denominator", "Sample Guidance",
    ]
    if submissions.empty or "primary_topic" not in submissions or "_feedback_reasons" not in submissions:
        return pd.DataFrame(columns=columns)
    working = submissions.copy()
    working["Question Category"] = (
        working["primary_topic"].fillna("Unclassified").astype(str).str.strip()
        .replace("", "Unclassified")
    )
    working["_selected_reason"] = working["_feedback_reasons"].map(
        lambda values: reason in values
    )
    grouped = working.groupby("Question Category", as_index=False).agg(
        Cases=("_selected_reason", "sum"),
        **{"Category Negative Cases": ("_submission_key", "nunique")},
    )
    grouped = grouped.loc[grouped["Cases"].gt(0)].copy()
    grouped["Cases"] = grouped["Cases"].astype(int)
    grouped["Category Negative Cases"] = grouped["Category Negative Cases"].astype(int)
    grouped["Share"] = grouped["Cases"] / grouped["Category Negative Cases"]
    grouped["Count / denominator"] = grouped.apply(
        lambda row: (
            f"{row['Cases']} of {row['Category Negative Cases']} negative · "
            f"{row['Share']:.1%}"
        ),
        axis=1,
    )
    grouped["Sample Guidance"] = grouped["Category Negative Cases"].map(
        lambda count: "Small sample — interpret cautiously."
        if count < FEEDBACK_SMALL_SAMPLE_THRESHOLD else ""
    )
    return grouped[columns].sort_values(
        ["Cases", "Category Negative Cases", "Question Category"],
        ascending=[False, False, True],
    ).reset_index(drop=True)


def response_issues_to_review(priority: pd.DataFrame) -> pd.DataFrame:
    """Translate visible response evidence into a plain-language review table."""
    required = {
        "primary_topic", "query_count", "unsuccessful_rate", "success_observations",
        "negative_feedback_rate", "feedback_observations",
    }
    columns = [
        "Question Category", "Total Questions", "Unsuccessful Responses",
        "Negative Feedback", "Main Signal",
    ]
    if priority.empty or not required.issubset(priority.columns):
        return pd.DataFrame(columns=columns)
    rows: list[dict] = []
    for _, row in priority.iterrows():
        unsuccessful, evaluated = _count_from_rate(
            row, "unsuccessful_rate", "success_observations"
        )
        negative, feedback_total = _count_from_rate(
            row, "negative_feedback_rate", "feedback_observations"
        )
        if not unsuccessful and not negative:
            continue
        total_questions = int(
            pd.to_numeric(pd.Series([row.get("query_count")]), errors="coerce")
            .fillna(0).iloc[0]
        )
        unsuccessful_rate = unsuccessful / evaluated if evaluated else 0
        negative_rate = negative / feedback_total if feedback_total else 0
        unsuccessful_text = f"{unsuccessful} of {evaluated} unsuccessful"
        if unsuccessful and evaluated:
            unsuccessful_text += f" · {unsuccessful_rate:.1%}"
        negative_text = f"{negative} of {feedback_total} feedback negative"
        if negative and feedback_total:
            negative_text += f" · {negative_rate:.1%}"
        if unsuccessful and negative:
            signal = "Unsuccessful responses + negative feedback"
        elif unsuccessful and _is_true(row.get("high_demand_flag")):
            signal = "High volume + some unsuccessful responses"
        elif unsuccessful:
            signal = "Some unsuccessful responses"
        elif negative and _is_true(row.get("high_demand_flag")):
            signal = "High volume + negative feedback"
        else:
            signal = "Negative feedback"
        if (evaluated and evaluated < FEEDBACK_SMALL_SAMPLE_THRESHOLD) or (
            feedback_total and feedback_total < FEEDBACK_SMALL_SAMPLE_THRESHOLD
        ):
            signal += " — small sample"
        rows.append({
            "Question Category": row["primary_topic"],
            "Total Questions": total_questions,
            "Unsuccessful Responses": unsuccessful_text,
            "Negative Feedback": negative_text,
            "Main Signal": signal,
        })
    return pd.DataFrame(rows, columns=columns).sort_values(
        ["Total Questions", "Question Category"], ascending=[False, True]
    ).reset_index(drop=True)


def filter_feedback_submissions(
    submissions: pd.DataFrame,
    *,
    topics: list[str] | None = None,
    reasons: list[str] | None = None,
    date_range: tuple[date, date] | None = None,
    has_written_feedback: bool = False,
) -> pd.DataFrame:
    """Apply the business-facing case filters without changing stored data."""
    filtered = submissions.copy()
    if topics and "primary_topic" in filtered:
        filtered = filtered.loc[filtered["primary_topic"].isin(topics)]
    if reasons and "_feedback_reasons" in filtered:
        selected = set(reasons)
        filtered = filtered.loc[
            filtered["_feedback_reasons"].map(lambda values: bool(selected.intersection(values)))
        ]
    if date_range and "timestamp" in filtered:
        dates = pd.to_datetime(filtered["timestamp"], errors="coerce").dt.date
        filtered = filtered.loc[dates.between(*date_range)]
    if has_written_feedback and "_has_written_feedback" in filtered:
        filtered = filtered.loc[filtered["_has_written_feedback"]]
    return filtered.reset_index(drop=True)


def _case_has_response_linkage(cases: pd.DataFrame) -> bool:
    if cases.empty or "ai_response" not in cases:
        return False
    response_present = cases["ai_response"].fillna("").astype(str).str.strip().ne("")
    identifiers = [
        column for column in ["feedback_id", "response_id", "message_id", "conversation_id", "query_id"]
        if column in cases
    ]
    identifier_present = (
        cases[identifiers].fillna("").astype(str).apply(lambda column: column.str.strip().ne("")).any(axis=1)
        if identifiers else pd.Series(False, index=cases.index)
    )
    return bool((response_present & identifier_present).any())


def _render_feedback_overview(feedback: pd.DataFrame) -> None:
    if feedback.empty or "total_feedback_submissions" not in feedback:
        _show_missing("Feedback overview could not be loaded.")
        return
    row = feedback.iloc[0]
    counts = {"total": row["total_feedback_submissions"], "positive": row["positive_count"],
              "negative": row["negative_count"], "general": row["general_count"],
              "negative_share": row["negative_feedback_share"]}
    if not counts["total"]:
        _show_missing("Overall GA feedback data could not be loaded.")
        return
    cards = st.container(key="feedback_metrics").columns(5)
    for card, label, value in zip(
        cards,
        ["Total feedback submissions", "Positive", "Negative", "General", "Negative share"],
        [
            _format_count(counts["total"]), _format_count(counts["positive"]),
            _format_count(counts["negative"]), _format_count(counts["general"]),
            _format_rate(counts["negative_share"]),
        ],
    ):
        card.metric(label, value)
    _section_intro("Feedback Balance", "Positive, negative, and general feedback shown together before issue detail.")
    balance = pd.DataFrame({
        "feedback": ["Positive", "Negative", "General"],
        "submissions": [counts["positive"], counts["negative"], counts["general"]],
    })
    with _chart_card(
        "Submitted feedback mix", "All recorded feedback types in the current synthetic selection.",
        key="feedback_balance",
    ):
        figure = px.bar(
            balance, x="feedback", y="submissions", text="submissions", color="feedback",
            labels={"feedback": "Feedback type", "submissions": "Submissions"},
            color_discrete_map={"Positive": "#167C80", "Negative": "#B66832", "General": "#7A8790"},
        )
        figure.update_layout(height=310, showlegend=False, margin=dict(l=5, r=10, t=10, b=5))
        figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero", nticks=6)
        _plotly_chart(figure, selection_key="feedback_selected", category_axis="x")
        _chart_caption(
            f"Negative feedback accounts for {counts['negative_share']:.1%} of all recorded feedback; "
            "the reason analysis below uses negative submissions only."
        )


def _render_feedback_reasons(exported: pd.DataFrame) -> None:
    summary = exported.rename(columns={"feedback_reason": "Reason", "negative_case_count": "Count",
                                        "percentage_of_negative_cases": "Percentage of negative feedback"}).copy()
    if summary.empty:
        st.info("Detailed dissatisfaction reason data is not available in the current dataset.")
        return
    with _chart_card(
        "Most common reasons for negative feedback",
        "Reasons selected by parents on negative-feedback submissions.",
        key="feedback_reasons",
    ):
        summary = summary.sort_values(["Count", "Reason"], ascending=[False, True])
        denominator = int(summary["negative_feedback_submissions"].iloc[0])
        summary["Count / denominator"] = summary["Count"].map(lambda n: f"{n} of {denominator} negative feedback submissions")
        summary["Display label"] = summary.apply(
            lambda row: f"{int(row['Count'])} cases · {float(row['Percentage of negative feedback']):.1%}",
            axis=1,
        )
        figure = px.bar(
            summary.sort_values("Count"), x="Count", y="Reason", orientation="h",
            text="Display label", custom_data=["Percentage of negative feedback", "Count / denominator"],
            labels={"Count": "Negative feedback submissions", "Reason": "Feedback reason"},
            color_discrete_sequence=["#356F76"],
        )
        figure.update_traces(
            textposition="outside", cliponaxis=False,
            hovertemplate="%{y}<br>%{customdata[1]}<br>Share of negative submissions: %{customdata[0]:.1%}<extra></extra>",
        )
        figure.update_layout(
            height=max(265, min(345, 40 * len(summary) + 95)), showlegend=False,
            margin=dict(l=10, r=100, t=10, b=5),
        )
        figure.update_xaxes(rangemode="tozero", dtick=1)
        _plotly_chart(figure, selection_key="explorer_reason")
        _chart_caption("Parents can select more than one reason, so percentages may not sum to 100%.")
def _render_feedback_reason_matrix(exported: pd.DataFrame) -> None:
    st.markdown("### Question Category × Feedback Reason")
    if exported.empty or not {"question_category", "feedback_reason", "case_count"}.issubset(exported):
        st.info("Question Category × Feedback Reason data is not available in the current dataset.")
        return
    matrix = exported.pivot(index="question_category", columns="feedback_reason", values="case_count").fillna(0)
    matrix = matrix.reindex(columns=OFFICIAL_FEEDBACK_REASONS, fill_value=0)
    category_totals = exported.groupby("question_category")["category_negative_cases"].first()
    customdata = [
        [
            [int(category_totals.get(category, 0)), value / category_totals.get(category, 1)]
            for value in matrix.loc[category].tolist()
        ]
        for category in matrix.index
    ]
    figure = go.Figure(data=go.Heatmap(
        z=matrix.values,
        x=matrix.columns.tolist(),
        y=matrix.index.tolist(),
        text=matrix.values,
        customdata=customdata,
        texttemplate="%{text}",
        hovertemplate=(
            "Question Category: %{y}<br>Feedback Reason: %{x}<br>"
            "Cases selecting reason: %{z}<br>Total negative cases in category: "
            "%{customdata[0]}<br>Share: %{customdata[1]:.1%}<extra></extra>"
        ),
        colorscale=[[0, "#F2F7F7"], [1, "#2F6B73"]],
        colorbar=dict(title="Submissions"),
    ))
    figure.update_layout(
        height=max(320, 42 * len(matrix.index) + 150),
        xaxis_title="Feedback Reason", yaxis_title="Question Category",
        margin=dict(l=10, r=20, t=20, b=10),
    )
    _plotly_chart(figure)
    st.caption(
        "Each cell counts negative feedback submissions that selected that reason. "
        "A submission can contribute to more than one reason column."
    )


def _written_feedback_text(value: object) -> str:
    if value is not None and pd.notna(value) and str(value).strip():
        return str(value).strip()
    return "No additional written feedback provided."


def _case_navigation_label(row: pd.Series) -> str:
    topic = str(row.get("primary_topic", "Unclassified")).strip() or "Unclassified"
    question = str(row.get("user_query", "Question unavailable")).strip() or "Question unavailable"
    if len(question) > 72:
        question = question[:69].rstrip() + "…"
    reasons = row.get("_feedback_reasons", ())
    reason_text = " + ".join(reasons) if reasons else "Reason not recorded"
    return f"{topic} · {reason_text} — “{question}”"


def _render_full_feedback_case(row: pd.Series, case_key: str) -> None:
    with st.container(border=True):
        if _integrated_page.get():
            st.markdown("#### Parent question")
            st.write(row.get("user_query", "Question unavailable"))
            st.markdown("#### AI response")
            st.write(row.get("ai_response", "Response unavailable"))
            st.caption(_written_feedback_text(row.get("feedback_comment")))
        question = str(row.get("user_query", "Question text is not available."))
        _grouped_item(
            f"{question[:150]}{'…' if len(question)>150 else ''}",
            row.get("primary_topic", "Unclassified"),
            reasons=row.get("_feedback_reasons", ()),
            note="Has written feedback" if str(row.get("feedback_comment", "")).strip() and pd.notna(row.get("feedback_comment")) else "No written comment",
        )
        with report_detail("View full case", identity=case_key) as opened:
            if opened:
                st.markdown("#### Parent asked")
                st.write(f'“{row.get("user_query", "Question text is not available.")}”')
                st.markdown("#### Sprout answered")
                if "SYNTHETIC" in str(row.get("data_notice", "")).upper() or "SYNTHETIC" in str(row.get("ai_response", "")).upper():
                    st.caption("SYNTHETIC RESPONSE — DEMONSTRATION ONLY")
                response = row.get("ai_response")
                if pd.notna(response) and str(response).strip():
                    st.write(response)
                else:
                    st.info("The full response is unavailable in this source.")
                st.markdown("#### Parent feedback")
                st.markdown("**Parent selected**")
                reasons = row.get("_feedback_reasons", ())
                if reasons:
                    chips = "".join(
                        f'<span class="reason-chip">{html.escape(reason)}</span>' for reason in reasons
                    )
                    st.markdown(chips, unsafe_allow_html=True)
                else:
                    st.caption("No feedback reason was recorded.")
                st.markdown("**Tell us more (Optional)**")
                st.write(f'“{_written_feedback_text(row.get("feedback_comment"))}”')
                metadata = [
                    ("Timestamp", "timestamp"), ("Journey stage", "user_type"),
                    ("Entry point", "entry_point"), ("Anonymised session", "session_id"),
                    ("Conversation ID", "conversation_id"), ("Response ID", "response_id"),
                    ("Message ID", "message_id"), ("Query ID", "query_id"),
                    ("Feedback ID", "feedback_id"),
                ]
                st.markdown("#### Technical details")
                shown = False
                for label, column in metadata:
                    value = row.get(column)
                    if column in row and pd.notna(value) and str(value).strip():
                        st.markdown(f"**{label}:** {html.escape(str(value))}")
                        shown = True
                if not shown:
                    st.caption("No additional context or identifiers are available.")


def _select_feedback_reason(reason: str) -> None:
    st.session_state["explorer_reason"] = reason
    st.session_state["explorer_category"] = None


def _select_feedback_category(category: str | None) -> None:
    st.session_state["explorer_category"] = category


def _render_feedback_explorer(tables: dict[str, pd.DataFrame], cases: pd.DataFrame) -> None:
    summary = tables["feedback_reason_summary"]
    categories = tables["feedback_reason_by_category"]
    if cases.empty or not {"feedback_reason", "negative_case_count"}.issubset(summary):
        st.info("Feedback cases and reasons are unavailable in this source.")
        return
    if not {"feedback_reason", "question_category", "case_count"}.issubset(categories):
        st.info("Question Category detail is unavailable in this source.")
        return

    # Reset defaults on source changes, while preserving selections during normal clicks.
    fingerprint = hashlib.sha256(
        (summary.to_json() + categories.to_json() + cases.to_json()).encode()
    ).hexdigest()
    counts = summary.groupby("feedback_reason")["negative_case_count"].sum()
    ranked_reasons = sorted(OFFICIAL_FEEDBACK_REASONS, key=lambda reason: (-counts.get(reason, 0), reason))
    if st.session_state.get("explorer_data_version") != fingerprint:
        st.session_state["explorer_data_version"] = fingerprint
        if st.session_state.get("explorer_reason") not in ranked_reasons:
            _select_feedback_reason(ranked_reasons[0])
    reason = st.session_state.get("explorer_reason", ranked_reasons[0])
    if _integrated_page.get():
        reason = st.selectbox("Feedback reason", ranked_reasons, key="explorer_reason",
                              on_change=lambda: st.session_state.update(explorer_category=None))
    if reason not in ranked_reasons:
        reason = ranked_reasons[0]
        _select_feedback_reason(reason)

    ranked_categories = categories.loc[categories["feedback_reason"].eq(reason)].copy()
    ranked_categories["question_category"] = ranked_categories["question_category"].fillna("Unclassified")
    ranked_categories = ranked_categories.groupby("question_category", as_index=False)["case_count"].sum()
    ranked_categories = ranked_categories.loc[ranked_categories["case_count"].gt(0)].sort_values(
        ["case_count", "question_category"], ascending=[False, True])
    available_categories = ranked_categories["question_category"].tolist()
    category = st.session_state.get("explorer_category")
    # Empty string means the deliberate All categories choice; None requests a default.
    if category is None or (category != "" and category not in available_categories):
        category = available_categories[0] if available_categories else ""
        st.session_state["explorer_category"] = category
    if _integrated_page.get():
        category = st.selectbox("Question category", ["", *available_categories],
                                key="explorer_category", format_func=lambda value: value or "All categories")

    panel = st.container(key="feedback_explorer")
    if _integrated_page.get():
        navigation, content = panel.container(), panel.container()
    else:
        navigation, content = panel.columns([1, 2.5], gap="large")
    if not _integrated_page.get():
        with navigation:
            st.markdown("**Feedback Reasons**")
            for option in ranked_reasons:
                count = int(counts.get(option, 0))
                st.button(
                    f"{option} · {count}", key=f"explorer_reason_{option}",
                    type="primary" if option == reason else "secondary", width="stretch",
                    on_click=_select_feedback_reason, args=(option,),
                )
            st.markdown("**Question Categories**")
            st.button(
                f"All categories · {int(ranked_categories['case_count'].sum())}",
                key="explorer_category_all", width="stretch",
                type="primary" if category == "" else "secondary",
                on_click=_select_feedback_category, args=("",),
            )
            for _, item in ranked_categories.iterrows():
                label = item["question_category"]
                st.button(
                    f"{label} · {int(item['case_count'])}", key=f"explorer_category_{label}",
                    width="stretch", type="primary" if label == category else "secondary",
                    on_click=_select_feedback_category, args=(label,),
                )
    with content, st.container(height=440 if _integrated_page.get() else 590,
                               border=False, key="feedback_case_list"):
        st.markdown(f"#### {reason} → {category or 'All categories'}")
        matching = filter_feedback_submissions(
            cases, reasons=[reason], topics=[category] if category else None,
        )
        st.markdown(f"**{len(matching)} matching cases**")
        if matching.empty:
            st.info("No cases match this selection.")
        else:
            if len(matching) < FEEDBACK_SMALL_SAMPLE_THRESHOLD:
                st.caption(f"Based on {len(matching)} matching cases. Small sample — interpret cautiously.")
            for position, (index, row) in enumerate(matching.iterrows()):
                _render_full_feedback_case(row, f"{index}:{position}")
    if not tables["feedback_reason_matrix"].empty:
        with report_detail("Advanced matrix view") as opened:
            if opened:
                _render_feedback_reason_matrix(tables["feedback_reason_matrix"])


def render_conversation_signals(tables: dict[str, pd.DataFrame], filters: dict[str, object]) -> None:
    """Extend conversation monitoring without changing the case-review workflow."""
    conversations = tables["cleaned_conversations"]
    ga_events = tables["cleaned_ga_events"]
    environment = str(filters["environment"])
    dates = filters["date_range"]
    granularity = str(filters["granularity"])
    selected = filter_extension_rows(
        conversations, environment=environment, date_range=dates, date_column="timestamp",
    )
    selected_events = filter_extension_rows(
        ga_events, environment=environment, date_range=dates, date_column="event_timestamp",
    )
    if selected.empty:
        _show_missing("Conversation signal data could not be loaded.")
        return

    session_key = "conversation_id" if "conversation_id" in selected else "session_id"
    sessions = selected[session_key].dropna().nunique() if session_key in selected else 0
    users = selected["user_id_anonymised"].dropna().nunique() if "user_id_anonymised" in selected else 0
    questions = len(selected)
    avg_questions = questions / sessions if sessions else None
    avg_per_user = questions / users if users else None
    grouped = selected.dropna(subset=[session_key]).groupby(session_key).size() if session_key in selected else pd.Series(dtype=int)
    follow_up_sessions = int(grouped.gt(1).sum())
    cards = st.container(key="conversation_signal_metrics").columns(5)
    for card, label, value, help_text in [
        (cards[0], "Unique Sprout users", _format_count(float(users)), "Distinct anonymised synthetic users with a recorded Sprout question."),
        (cards[1], "Conversation sessions", _format_count(float(sessions)), "Distinct synthetic conversation identifiers."),
        (cards[2], "User messages", _format_count(float(questions)), "Rows in the synthetic conversation log; not GA message events."),
        (cards[3], "Messages per user", _format_number(avg_per_user), "Recorded user messages divided by distinct active Sprout users."),
        (cards[4], "Messages per session", _format_number(avg_questions), "Recorded user messages divided by identified conversation sessions."),
    ]:
        card.metric(label, value, help=help_text)

    input_types = question_input_types(selected_events)
    intensity = conversation_intensity(selected)
    _section_intro("Conversation Characteristics", "How parents submit questions and how much interaction each conversation contains.")
    input_col, intensity_col = st.container(key="conversation_characteristics").columns(2, gap="medium")
    with input_col:
        with _chart_card(
            "User question input types",
            "Quick replies and free-text messages in the selected synthetic GA events.",
            key="question_input_types",
        ):
            if not input_types.empty:
                figure = px.bar(
                    input_types, x="input_type", y="message_count", text="message_count",
                    labels={"input_type": "Input type", "message_count": "User messages"},
                    color_discrete_sequence=["#167C80"],
                )
                figure.update_layout(height=380, margin=dict(l=5, r=10, t=10, b=10))
                figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero")
                _plotly_chart(figure)
                _chart_caption("GA-shaped message triggers distinguish quick replies from free-text input in the demo data.")
            else:
                _show_missing("Question input-type data could not be loaded.")
    with intensity_col:
        with _chart_card(
            "Conversation intensity",
            "Conversations grouped by their recorded number of user questions.",
            key="conversation_intensity",
        ):
            if not intensity.empty:
                figure = px.bar(
                    intensity, x="intensity", y="conversations", text="conversations",
                    labels={"intensity": "Questions in conversation", "conversations": "Conversations"},
                    color_discrete_sequence=["#5A9A9D"],
                )
                figure.update_layout(height=380, margin=dict(l=5, r=10, t=10, b=10))
                figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero")
                _plotly_chart(figure)
                _chart_caption("Conversation counts remain separate from GA website sessions and message events.")
            else:
                _show_missing("Conversation-intensity data could not be calculated.")

    languages = language_distribution(selected)
    if not languages.empty:
        _section_intro("Language Distribution", "Aggregated language labels supplied by the synthetic conversation source.")
        figure = px.bar(
            languages, x="question_count", y="language", orientation="h", text="question_count",
            labels={"question_count": "Questions", "language": "Language"},
            color_discrete_sequence=["#167C80"],
        )
        _plotly_chart(figure)
    with report_detail("Proposed metrics and source validation") as opened:
        if opened:
            st.dataframe(pd.DataFrame([
                {"Metric": "Quick-reply usage by pillar", "Status": "Partial", "Reason": "Quick-reply input is recorded, but the message events do not carry a verified pillar."},
                {"Metric": "Language distribution", "Status": "Requires Validation", "Reason": "No validated language field is present in the bundled conversation table."},
                {"Metric": "Translation request volume", "Status": "Requires Use-case Validation", "Reason": "No translation feature or request type is assumed."},
                {"Metric": "Chat activity by hour and weekday", "Status": "Requires Validation", "Reason": "The existing heatmap is Parent Portal page views, not Sprout conversation starts."},
            ]), hide_index=True, width="stretch")
    return

    trend = conversation_quality_trend(selected, granularity)
    _section_intro("Response Quality & Feedback", "Which recorded signals may deserve closer review and how users rated responses.")
    quality_col, feedback_col = st.container(key="conversation_quality").columns(2, gap="medium")
    with quality_col:
        with _chart_card(
            "Recorded evaluation flags",
            "Observed synthetic fallback, unresolved, and guardrail indicators.",
            key="evaluation_flags",
        ):
            if not trend.empty:
                figure = go.Figure()
                for label, column, color in [
                    ("Fallback / unable to answer", "fallback_count", "#B66832"),
                    ("Potentially unresolved", "unsuccessful_count", "#8A5A44"),
                    ("Guardrail triggered", "guardrail_count", "#6653A1"),
                ]:
                    figure.add_scatter(
                        x=trend["period"], y=trend[column], name=label,
                        mode="lines+markers", line=dict(width=2, color=color), marker=dict(size=5),
                    )
                figure.update_layout(
                    height=285, hovermode="x unified",
                    xaxis_title=granularity, yaxis_title="Questions",
                    legend=dict(orientation="h", y=1.18, x=0), margin=dict(l=5, r=10, t=55, b=5),
                )
                figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero")
                _plotly_chart(figure)
            else:
                _show_missing("Evaluation trends could not be calculated.")
    with feedback_col:
        with _chart_card(
            "Submitted response ratings",
            "Positive and negative ratings recorded in the conversation layer.",
            key="response_ratings",
        ):
            if not trend.empty:
                figure = go.Figure()
                for label, column, color in [
                    ("Positive", "positive_feedback", "#167C80"),
                    ("Negative", "negative_feedback", "#B66832"),
                ]:
                    figure.add_bar(x=trend["period"], y=trend[column], name=label, marker_color=color)
                figure.update_layout(
                    height=285, barmode="group",
                    xaxis_title=granularity, yaxis_title="Ratings",
                    legend=dict(orientation="h", y=1.14, x=0), margin=dict(l=5, r=10, t=50, b=5),
                )
                figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero")
                _plotly_chart(figure)
            else:
                _show_missing("Feedback trends could not be calculated.")
    st.caption("Fallback, guardrail, success, and feedback flags come from the separate synthetic conversation layer—not GA4.")

    languages = language_distribution(selected)
    if not languages.empty:
        st.markdown("#### Language distribution")
        figure = px.bar(
            languages, x="question_count", y="language", orientation="h", text="question_count",
            labels={"question_count": "Questions", "language": "Language"},
            color_discrete_sequence=["#167C80"],
        )
        _plotly_chart(figure)
    with report_detail("Metrics awaiting source validation") as opened:
        if opened:
            st.dataframe(pd.DataFrame([
                {"Metric": "Language distribution", "Required source": "Validated language field or approved classifier output", "Status": "Pending data validation"},
                {"Metric": "PII detection categories", "Required source": "Aggregated safety or DLP events; no sensitive text", "Status": "Pending data validation"},
                {"Metric": "LLM-as-a-Judge outcomes", "Required source": "Separate evaluation pipeline and calibration results", "Status": "Pending technical validation"},
                {"Metric": "PP application feedback", "Required source": "PP application-feedback service", "Status": "Source not currently ingested"},
            ]), hide_index=True, width="stretch")


def render_quality_page(
    tables: dict[str, pd.DataFrame], filters: dict[str, object],
    subpage: str = "Feedback Overview",
) -> None:
    cases = tables["feedback_cases"].rename(columns={
        "question_category": "primary_topic", "journey_stage": "user_type",
        "anonymised_session_id": "session_id"}).copy()
    cases = filter_extension_rows(
        cases, environment=str(filters["environment"]),
        date_range=filters["date_range"], date_column="timestamp",
    )
    links = tables["feedback_case_reasons"]
    if not cases.empty and "feedback_id" in cases:
        reason_map = links.drop_duplicates(["feedback_id", "feedback_reason"]).groupby("feedback_id")["feedback_reason"].agg(list).to_dict() if {"feedback_id", "feedback_reason"}.issubset(links) else {}
        cases["_feedback_reasons"] = cases["feedback_id"].map(lambda value: reason_map.get(value, []))
        cases["_submission_key"] = cases["feedback_id"].astype(str)
        if "primary_topic" not in cases:
            cases["primary_topic"] = "Unclassified"
        cases["primary_topic"] = cases["primary_topic"].fillna("Unclassified")
        cases["_has_written_feedback"] = cases.get("feedback_comment", pd.Series("", index=cases.index)).fillna("").astype(str).str.strip().ne("")
    submissions = cases

    if subpage == "Feedback Overview":
        events = filter_extension_rows(
            tables["cleaned_ga_events"], environment=str(filters["environment"]),
            date_range=filters["date_range"], date_column="event_timestamp",
        )
        labels = events.get("feedback_type", pd.Series(dtype="string")).fillna("unknown").astype(str).str.lower()
        counts = labels[labels.isin(["positive", "negative", "general"])].value_counts()
        feedback_overview = pd.DataFrame([{
            "total_feedback_submissions": int(counts.sum()),
            "positive_count": int(counts.get("positive", 0)),
            "negative_count": int(counts.get("negative", 0)),
            "general_count": int(counts.get("general", 0)),
            "negative_feedback_share": float(counts.get("negative", 0) / counts.sum()) if counts.sum() else 0,
        }]) if counts.sum() else tables["feedback_overview"]
        _render_feedback_overview(feedback_overview)
        category = st.session_state.get("feedback_selected")
        if category in {"Positive", "General"}:
            st.caption(f"{category} selected")
            st.info("The separate conversation export provides detailed reasons for negative feedback only.")
            return
        if not submissions.empty:
            st.caption(
                f"Detailed reasons below use {len(submissions):,} negative feedback submissions "
                "from the separate conversation/backend layer."
            )
        filtered_reason_summary = feedback_reason_summary(submissions)
        if not filtered_reason_summary.empty:
            filtered_reason_summary = filtered_reason_summary.rename(columns={
                "Reason": "feedback_reason",
                "Count": "negative_case_count",
                "Percentage of negative feedback": "percentage_of_negative_cases",
            })
            filtered_reason_summary["negative_feedback_submissions"] = len(submissions)
        _render_feedback_reasons(
            filtered_reason_summary if not filtered_reason_summary.empty
            else tables["feedback_reason_summary"]
        )
    elif subpage == "Conversation Signals":
        render_conversation_signals(tables, filters)
    elif subpage == "Explore Feedback Cases":
        _render_feedback_explorer(tables, submissions)


def render_operations_page(tables: dict[str, pd.DataFrame], filters: dict[str, object]) -> None:
    """Render decision-useful proposed operations metrics for business stakeholders."""
    conversations = tables["cleaned_conversations"]
    environment = str(filters["environment"])
    dates = filters["date_range"]
    granularity = str(filters["granularity"])
    selected = filter_extension_rows(
        conversations, environment=environment, date_range=dates, date_column="timestamp",
    )
    operations = operational_demo(selected)
    _metric_status("Proposed Operational Metrics")
    st.caption("Illustrative data. Actual monitoring sources are pending validation.")
    if operations.empty:
        _show_missing("Illustrative operations data could not be generated from the selected demo period.")
        return

    _section_intro(
        "Service Reliability",
        "Are the proposed service indicators stable enough to support a dependable experience?",
    )
    availability = float(pd.to_numeric(operations["availability"], errors="coerce").mean())
    error_rate = float(pd.to_numeric(operations["api_error_rate"], errors="coerce").mean())
    latency_samples = operational_latency_samples(selected)
    latency_values = pd.to_numeric(latency_samples["latency_ms"], errors="coerce").dropna()
    average_ms = float(latency_values.mean()) if not latency_values.empty else 0
    p50_ms = float(latency_values.quantile(.50)) if not latency_values.empty else 0
    p95_ms = float(latency_values.quantile(.95)) if not latency_values.empty else 0
    cards = st.container(key="operations_metrics").columns(3)
    for card, label, value, help_text in [
        (cards[0], "System Availability", _format_rate(availability),
         "Share of monitored time the service was available. Helps indicate continuity. Requires uptime or synthetic-monitoring records."),
        (cards[1], "API Error Rate", _format_rate(error_rate),
         "Share of monitored API requests returning an error. Helps identify technical instability. Requires API gateway or application logs."),
        (cards[2], "P95 Response Time", f"{p95_ms / 1000:.2f}s",
         "95% of measured technical requests completed within this time. Helps identify slower requests. Requires application performance traces."),
    ]:
        card.metric(label, value, help=help_text)

    latency_col, alerts_col = st.container(key="operations_reliability").columns([6, 4], gap="small")
    with latency_col:
        with _chart_card(
            f"Technical response time by {granularity.lower()}",
            "P95 is the primary slow-request indicator; P50 and average provide supporting context.",
            key="technical_response_time",
        ):
            latency_samples["period"] = time_bucket(latency_samples["timestamp"], granularity)
            latency_trend = latency_samples.groupby("period", as_index=False).agg(
                average_response_ms=("latency_ms", "mean"),
                p50_response_ms=("latency_ms", "median"),
                p95_response_ms=("latency_ms", lambda values: values.quantile(.95)),
            )
            figure = go.Figure()
            for label, column, color, width in [
                ("P95", "p95_response_ms", "#B66832", 3),
                ("Average", "average_response_ms", "#4F7FA3", 1.8),
                ("P50", "p50_response_ms", "#167C80", 1.8),
            ]:
                figure.add_scatter(
                    x=latency_trend["period"], y=latency_trend[column] / 1000, name=label,
                    mode="lines+markers", line=dict(width=width, color=color), marker=dict(size=4),
                )
            figure.update_layout(
                height=390, hovermode="x unified", xaxis_title=granularity, yaxis_title="Seconds",
                legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
                margin=dict(l=5, r=10, t=52, b=32),
            )
            figure.update_xaxes(tickangle=0, nticks=4, tickformat="%b %Y" if granularity == "Month" else "%d %b")
            figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero")
            _plotly_chart(figure)
            _chart_caption("These synthetic technical request timings do not represent complete user-perceived AI response time.")
    with alerts_col:
        with _chart_card(
            "Alert summary", "Proposed alerts by severity in the selected period.",
            key="alert_summary",
        ):
            alert_totals = pd.DataFrame({
                "severity": ["Critical", "Warning"],
                "alerts": [int(operations["critical_alerts"].sum()), int(operations["warning_alerts"].sum())],
            })
            figure = px.bar(
                alert_totals, x="alerts", y="severity", orientation="h", text="alerts",
                labels={"severity": "", "alerts": "Alerts"}, color="severity",
                color_discrete_map={"Critical": "#984B4B", "Warning": "#B97835"},
            )
            maximum_alerts = max(int(alert_totals["alerts"].max()), 1)
            figure.update_traces(textposition="outside", cliponaxis=False)
            figure.update_xaxes(range=[0, maximum_alerts * 1.25], gridcolor="#E9EEEE", dtick=max(1, maximum_alerts // 3))
            figure.update_layout(height=370, showlegend=False, margin=dict(l=5, r=35, t=20, b=5))
            _plotly_chart(figure)
            _chart_caption("Illustrative counts; monitoring thresholds, severity rules, and ownership are not yet defined.")

    with report_detail("Supporting reliability metrics") as opened:
        if opened:
            support = st.columns(2)
            support[0].metric(
                "Average Technical Response Time", f"{average_ms / 1000:.2f}s",
                help="Average measured technical request duration. Useful for overall monitoring, but it can hide slower requests. Requires application performance traces.",
            )
            support[1].metric(
                "P50 Response Time", f"{p50_ms / 1000:.2f}s",
                help="50% of measured technical requests completed within this time. Shows typical technical performance. Requires application performance traces.",
            )

    _section_intro(
        "AI Evaluation & Human Review",
        "How much proposed automated screening and human review activity would require oversight?",
    )
    review = operations.copy()
    review["period"] = time_bucket(review["date"], granularity)
    review = review.groupby("period", as_index=False)[
        ["question_count", "llm_judge_flagged", "human_reviewed"]
    ].sum()
    total_questions = int(review["question_count"].sum())
    total_reviewed = int(review["human_reviewed"].sum())
    total_flagged = int(review["llm_judge_flagged"].sum())
    review_cards = st.container(key="review_metrics").columns(3)
    review_cards[0].metric(
        "LLM Judge Flagged Conversations", _format_count(float(total_flagged)),
        help="Conversations identified by an automated evaluator for possible further review. A flag is not a confirmed failure. Requires a calibrated evaluation pipeline.",
    )
    review_cards[1].metric(
        "Human Review Coverage", _format_rate(_safe_rate(total_reviewed, total_questions)),
        help="Percentage of the provisional demo population reviewed by a human. The eligible denominator must be defined before production use. Requires a review log and sampling policy.",
    )
    review_cards[2].metric(
        "Human-reviewed Conversations", _format_count(float(total_reviewed)),
        help="Number of synthetic conversations marked as human reviewed. Helps show review workload. Requires a governed review log.",
    )
    with _chart_card(
        f"Evaluation and review activity by {granularity.lower()}",
        "Automated flags indicate review candidates, while human-reviewed counts show illustrative review activity.",
        key="evaluation_review_activity",
    ):
        figure = go.Figure()
        for label, column, color in [
            ("LLM Judge flagged", "llm_judge_flagged", "#7162A6"),
            ("Human reviewed", "human_reviewed", "#167C80"),
        ]:
            figure.add_bar(x=review["period"], y=review[column], name=label, marker_color=color)
        figure.update_layout(
            height=126, barmode="group", xaxis_title=granularity, yaxis_title="Conversations",
            legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
            margin=dict(l=5, r=10, t=28, b=32),
        )
        figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero", nticks=4)
        _plotly_chart(figure)
        _chart_caption("The dashboard does not run an evaluator; flags are synthetic review candidates, not confirmed response failures.")

    _section_intro(
        "Token Usage & Cost",
        "What level of illustrative AI processing activity and estimated cost would need monitoring?",
    )
    token_trend = operations.copy()
    token_trend["period"] = time_bucket(token_trend["date"], granularity)
    token_trend = token_trend.groupby("period", as_index=False)[
        ["input_tokens", "output_tokens", "estimated_cost_usd"]
    ].sum()
    total_tokens = float(token_trend["input_tokens"].sum() + token_trend["output_tokens"].sum())
    total_cost = float(token_trend["estimated_cost_usd"].sum())
    token_cards = st.container(key="token_metrics").columns(2)
    token_cards[0].metric(
        "Total Token Usage", f"{total_tokens:,.0f}",
        help="Combined illustrative input and output tokens processed. Helps estimate model workload. Requires model usage records.",
    )
    token_cards[1].metric(
        "Estimated Processing Cost", f"US${total_cost:.2f}",
        help="Illustrative estimated AI processing cost, not actual HPB billing expenditure. Requires validated usage records and approved billing rates.",
    )
    token_col, cost_col = st.container(key="token_breakdown").columns([7, 3], gap="medium")
    with token_col:
        with _chart_card(
            f"Token usage by {granularity.lower()}",
            "Input and output tokens remain visible as supporting workload detail.",
            key="token_usage",
        ):
            figure = go.Figure()
            for label, column, color in [
                ("Input tokens", "input_tokens", "#4F7FA3"),
                ("Output tokens", "output_tokens", "#167C80"),
            ]:
                figure.add_bar(x=token_trend["period"], y=token_trend[column], name=label, marker_color=color)
            figure.update_layout(
                height=135, barmode="group", xaxis_title=granularity, yaxis_title="Tokens",
                legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
                margin=dict(l=5, r=10, t=28, b=32),
            )
            figure.update_yaxes(gridcolor="#E9EEEE", rangemode="tozero")
            figure.update_xaxes(tickangle=0, nticks=5, tickformat="%b %Y" if granularity == "Month" else "%d %b")
            _plotly_chart(figure)
    with cost_col:
        with _summary_card("Processing breakdown", key="processing_breakdown"):
            st.caption("Supporting assumptions for the selected period.")
            _summary_item("Input tokens", f"{token_trend['input_tokens'].sum():,.0f}")
            _summary_item("Output tokens", f"{token_trend['output_tokens'].sum():,.0f}")
            _summary_item("Illustrative estimate", f"US${total_cost:.2f}")
            _chart_caption("Uses fixed synthetic assumptions—not vendor pricing, validated rates, or HPB billing records.")

    with report_detail("Metric Definitions & Data Requirements") as opened:
        if opened:
            st.dataframe(pd.DataFrame([
                {"Metric": "System Availability", "Definition": "Share of monitored time the service is available", "Why it matters": "Signals continuity", "Unit": "%", "Required source": "Uptime or synthetic-monitoring records", "Status": "Pending validation"},
                {"Metric": "API Error Rate", "Definition": "Share of monitored API requests returning an error", "Why it matters": "Signals technical instability", "Unit": "%", "Required source": "API gateway or application logs", "Status": "Pending validation"},
                {"Metric": "Average / P50 / P95 Response Time", "Definition": "Technical request-duration summaries", "Why it matters": "Shows typical and slower requests", "Unit": "seconds", "Required source": "Application performance traces", "Status": "Not end-to-end user response time"},
                {"Metric": "Critical / Warning Alerts", "Definition": "Alerts grouped by agreed severity", "Why it matters": "Supports incident prioritisation", "Unit": "alerts", "Required source": "Monitoring and incident platform", "Status": "Pending rules and ownership"},
                {"Metric": "LLM Judge Flagged Conversations", "Definition": "Automated-evaluator review candidates", "Why it matters": "Focuses further review", "Unit": "conversations", "Required source": "Calibrated evaluation pipeline", "Status": "Not confirmed failures"},
                {"Metric": "Human Review Coverage", "Definition": "Reviewed conversations divided by an eligible population", "Why it matters": "Shows review reach", "Unit": "%", "Required source": "Sampling policy and review log", "Status": "Denominator not validated"},
                {"Metric": "Total Token Usage", "Definition": "Combined input and output tokens", "Why it matters": "Indicates model workload", "Unit": "tokens", "Required source": "Model usage records", "Status": "Proposed metric"},
                {"Metric": "Estimated Processing Cost", "Definition": "Usage multiplied by transparent assumed rates", "Why it matters": "Supports planning", "Unit": "USD", "Required source": "Validated usage and approved rates", "Status": "Not actual expenditure"},
            ]), hide_index=True, width="stretch")


def render_integrated_report(page, tables, filters):
    """Compose related analytical groups simultaneously on one report body."""
    report = REPORT_FOR_VIEW[page]
    token = _integrated_page.set(True)
    try:
        if report == "Sprout Usage & Journey":
            with st.container(key="integrated_usage"):
                render_conversation_signals(tables, filters)
            with st.container(key="integrated_journey"):
                render_engagement_page(tables, filters, view="journey")
        elif report == "Parent Needs":
            topics, recurring = st.columns([1, 1], gap="small")
            with topics, st.container(key="integrated_topics"):
                render_parent_needs_page(tables, filters)
            with recurring, st.container(key="integrated_recurring"):
                render_repeated_questions_page(tables, filters)
        elif report == "Feedback & Quality":
            analysis, evidence = st.columns([1.1, 1], gap="small")
            with analysis, st.container(key="integrated_feedback"):
                render_quality_page(tables, filters, "Feedback Overview")
            with evidence, st.container(key="integrated_cases"):
                render_quality_page(tables, filters, "Explore Feedback Cases")
        render_metric_traceability(page)
    finally:
        _integrated_page.reset(token)


def main() -> None:
    st.set_page_config(
        page_title="Sprout AI Analytics Prototype", page_icon="🌱",
        layout="wide", initial_sidebar_state="expanded",
    )
    st.markdown(
        """
        <style>
        :root {
            --dashboard-font: Arial, Helvetica, sans-serif;
            --space-related: .25rem;
            --space-control: .5rem;
            --space-content: .75rem;
            --space-heading: 1rem;
            --space-section: 1.5rem;
            --space-page: 2rem;
            --color-teal: #167C80;
            --color-blue: #4F7FA3;
            --color-violet: #7162A6;
            --color-amber: #B97835;
            --color-critical: #984B4B;
        }
        html, body, [data-testid="stApp"] {
            font-family: var(--dashboard-font);
            text-size-adjust: 100%;
            -webkit-text-size-adjust: 100%;
        }
        [data-testid="stAppViewContainer"] {background: #F5F7F9;}
        [data-testid="stHeader"] {background: rgba(245, 247, 249, .96);}
        .block-container {padding-top: 2.25rem; padding-bottom: var(--space-page); max-width: 1440px;}
        section[data-testid="stSidebar"] {
            min-width: 232px; max-width: 240px; background: #18364F;
            border-right: 1px solid #102A3E;
        }
        section[data-testid="stSidebar"] > div {width: 232px; background: #18364F;}
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {color: #DCE6ED;}
        section[data-testid="stSidebar"] hr {border-color: rgba(255,255,255,.18);}
        section[data-testid="stSidebar"] [data-testid="stButton"] button {
            justify-content: flex-start; min-height: 2.2rem; border-radius: 0;
            border: 1px solid rgba(255,255,255,.16); background: transparent; color: #DCE6ED;
        }
        section[data-testid="stSidebar"] [data-testid="stButton"] button p {color: inherit;}
        section[data-testid="stSidebar"] [data-testid="stButton"] button:hover {
            border-color: rgba(255,255,255,.34); background: rgba(255,255,255,.08); color: #FFFFFF;
        }
        section[data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"] {
            border: 0; border-left: 4px solid #F2C94C; background: #31536D; color: #FFFFFF;
        }
        section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button {color: #DCE6ED;}
        .workspace-title {font-size: .92rem; font-weight: 750; letter-spacing: .04em; line-height: 1.45; color: #FFFFFF; margin: .35rem 0 1.25rem;}
        .nav-group {font-size: .68rem; font-weight: 750; letter-spacing: .08em; color: #AEBFCA; margin: 1rem 0 .35rem;}
        .nav-group-first {margin-top: 0;}
        [data-testid="stAppViewContainer"]:has(.st-key-beta_testing_module) .block-container {
            max-width: none; padding: 1.55rem .25rem .25rem;
        }
        [data-testid="stApp"]:has(.st-key-beta_testing_module) header[data-testid="stHeader"] {
            height: 1.55rem; min-height: 1.55rem;
        }
        [data-testid="stApp"]:has(.st-key-beta_testing_module) section[data-testid="stSidebar"] {
            min-width: 188px; max-width: 188px;
        }
        [data-testid="stApp"]:has(.st-key-beta_testing_module) section[data-testid="stSidebar"] > div {
            width: 188px;
        }
        [data-testid="stApp"]:has(.st-key-beta_testing_module) section[data-testid="stSidebar"] [data-testid="stButton"] button {
            min-height: 2rem; font-size: .82rem;
        }
        [data-testid="stApp"]:has(.st-key-beta_testing_module) section[data-testid="stSidebar"] .workspace-title {
            font-size: .82rem; margin-bottom: .8rem;
        }
        .st-key-beta_testing_module [data-testid="stElementContainer"]:has(> iframe) {
            height: auto !important;
            min-height: 0 !important;
            flex: 0 0 auto !important;
            aspect-ratio: 16 / 9;
        }
        .st-key-beta_testing_module [data-testid="stIFrame"] {
            height: 100% !important;
        }
        .st-key-beta_testing_module iframe {
            display: block; width: 100%;
            height: 100% !important;
            border: 0; background: #F6F8FC;
        }
        [data-testid="stVerticalBlock"] {gap: var(--space-content);}
        [data-testid="stHorizontalBlock"] {gap: var(--space-heading);}
        :is(.st-key-activity_section, .st-key-entry_section, .st-key-needs_top,
            .st-key-needs_trend, .st-key-portal_trends,
            .st-key-portal_patterns, .st-key-operations_reliability) [data-testid="stHorizontalBlock"] {
            gap: var(--space-heading);
        }
        .st-key-feedback_explorer [data-testid="stHorizontalBlock"] {gap: var(--space-page);}
        .st-key-needs_trend [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] {
            gap: var(--space-heading);
        }
        h1 {color: #18364F; font-size: 1.85rem !important; line-height: 1.2 !important; font-weight: 720 !important; padding: 0 0 .35rem !important; margin: 0;}
        h3 {
            font-size: 1.25rem !important; line-height: 1.3 !important; font-weight: 650 !important;
            padding: var(--space-content) 0 .45rem !important; margin: 0;
        }
        h4 {
            font-size: 1rem !important; line-height: 1.35 !important; font-weight: 650 !important;
            padding: var(--space-control) 0 var(--space-control) !important; margin: 0;
        }
        .section-description {
            color: #69747A; font-size: .84rem; line-height: 1.45;
            margin: -.15rem 0 var(--space-content);
        }
        h4.chart-title {
            color: #29343D; font-size: 1rem !important; font-weight: 650;
            line-height: 1.35 !important; padding: 0 !important; margin: 0 !important;
        }
        .chart-subtitle {color: #717B81; font-size: .8rem; line-height: 1.4; margin-top: .2rem; margin-bottom: .3rem;}
        [data-testid="stCaptionContainer"] p {
            font-size: .78rem; line-height: 1.45; color: #717B81;
            overflow-wrap: anywhere;
        }
        [data-testid="stCaptionContainer"] {margin-bottom: 0 !important;}
        [data-testid="stVerticalBlockBorderWrapper"] {
            border-color: #D8E1E7 !important; border-radius: 0 !important;
            background: #FFFFFF;
        }
        [data-testid="stVerticalBlockBorderWrapper"] > div {padding: 1rem 1rem .95rem;}
        [class*="st-key-chart_card_"] {
            width: 100%; height: 100%; min-width: 0;
            gap: var(--space-control);
        }
        [data-testid="stLayoutWrapper"]:has(> [class*="st-key-chart_card_"]) {
            flex: 1 1 auto;
        }
        [class*="st-key-chart_card_"] [data-testid="stPlotlyChart"] {
            min-width: 0;
        }
        [class*="st-key-chart_card_"] > [data-testid="stElementContainer"]:last-child
        [data-testid="stCaptionContainer"] {
            padding-top: var(--space-related);
            padding-bottom: var(--space-related);
        }
        [class*="st-key-chart_card_"] > [data-testid="stElementContainer"]:last-child:has(
            [data-testid="stCaptionContainer"]
        ) {
            margin-top: auto;
        }
        [class*="st-key-chart_card_"] [data-testid="stCaptionContainer"] {
            margin-bottom: 0 !important;
        }
        :is(.st-key-portal_trends, .st-key-portal_patterns,
            .st-key-activity_section, .st-key-entry_section, .st-key-needs_top,
            .st-key-needs_trend, .st-key-conversation_characteristics,
            .st-key-conversation_quality, .st-key-operations_reliability,
            .st-key-token_breakdown) [data-testid="stHorizontalBlock"] {
            align-items: stretch;
        }
        :is(.st-key-portal_trends, .st-key-portal_patterns,
            .st-key-activity_section, .st-key-entry_section, .st-key-needs_top,
            .st-key-needs_trend, .st-key-conversation_characteristics,
            .st-key-conversation_quality, .st-key-operations_reliability,
            .st-key-token_breakdown) [data-testid="stColumn"] {
            display: flex; min-width: 0;
        }
        :is(.st-key-portal_trends, .st-key-portal_patterns,
            .st-key-activity_section, .st-key-entry_section, .st-key-needs_top,
            .st-key-needs_trend, .st-key-conversation_characteristics,
            .st-key-conversation_quality, .st-key-operations_reliability,
            .st-key-token_breakdown) [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {
            width: 100%; height: 100%;
        }
        [role="tabpanel"] {padding-top: var(--space-heading);}
        [role="tabpanel"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:first-child:has([data-testid="stCaptionContainer"]) {
            margin-bottom: var(--space-content);
        }
        [data-testid="stExpander"] summary {padding: var(--space-control) var(--space-content);}
        [data-testid="stExpanderDetails"] {padding: var(--space-heading);}
        section[data-testid="stSidebar"] [data-testid="stExpander"] {
            border: 0; background: transparent;
        }
        section[data-testid="stSidebar"] [data-testid="stExpander"] summary {
            min-height: 2.35rem; padding: .35rem .15rem;
        }
        section[data-testid="stSidebar"] [data-testid="stExpanderDetails"] {
            padding: .15rem 0 .1rem .7rem;
        }
        section[data-testid="stSidebar"] [data-testid="stExpanderDetails"] button {
            min-height: 2.05rem; font-size: .84rem;
        }
        [data-testid="stCaptionContainer"] p {margin-bottom: 0;}
        .grouped-item {
            padding: var(--space-related) 0 var(--space-content); margin-bottom: var(--space-related);
            border-bottom: 1px solid #E9EEEE;
            overflow-wrap: anywhere;
        }
        .grouped-item-title {color: #29343D; font-size: 1rem; font-weight: 600; line-height: 1.4;}
        .grouped-item-meta {
            color: #707680; font-size: .85rem; line-height: 1.4;
            margin-top: var(--space-related); white-space: pre-line;
        }
        .grouped-item-reasons {margin-top: var(--space-control);}
        h4.summary-heading {
            color: #35434D; font-size: 1rem !important; font-weight: 600;
            padding: var(--space-control) 0 var(--space-heading) !important; margin: 0;
        }
        .summary-insight {
            padding-bottom: var(--space-content); margin-bottom: var(--space-related);
            border-bottom: 1px solid #E9EEEE; overflow-wrap: anywhere;
        }
        .summary-value {color: #202D36; font-size: 1.25rem; font-weight: 700; line-height: 1.3;}
        .summary-descriptor, .summary-note {
            color: #707680; font-size: .85rem; font-weight: 400; line-height: 1.45;
            margin-top: var(--space-related);
        }
        .summary-note {margin-top: var(--space-control);}
        .st-key-repeated_details [data-testid="stExpander"] {
            border: none; border-radius: 0;
        }
        .st-key-repeated_details [data-testid="stExpander"] summary {
            padding: var(--space-related) 0; min-height: 0;
        }
        .st-key-repeated_details [data-testid="stExpander"] summary p {font-size: .85rem;}
        [data-testid="stTabs"] [role="tablist"] {gap: var(--space-section);}
        [data-testid="stTabs"] [role="tab"] {height: 2.5rem;}
        .demo-indicator {
            display: inline-block; color: #18364F; background: #FFF8DF;
            border: 1px solid #E7D28A; border-left: 4px solid #F2C94C; border-radius: 0;
            padding: .18rem .58rem; margin: 0 0 var(--space-heading);
            font-size: .78rem; font-weight: 650;
        }
        .st-key-global_filter_toolbar {
            background: #FFFFFF; border: 1px solid #D8E1E7; border-radius: 0;
            padding: .6rem .75rem; margin-bottom: var(--space-related);
        }
        .st-key-global_filter_toolbar [data-testid="stHorizontalBlock"] {gap: .75rem; align-items: end;}
        .st-key-global_filter_toolbar [data-testid="stSelectbox"] > div > div,
        .st-key-global_filter_toolbar [data-testid="stDateInput"] input,
        .st-key-global_filter_toolbar [data-testid="stButton"] button {min-height: 2.4rem;}
        .st-key-global_filter_toolbar .st-key-reset_global_filters button {
            border: 1px solid #D9AE28; border-radius: 0; background: #F2C94C;
            color: #273847; font-weight: 750;
        }
        .st-key-global_filter_toolbar .st-key-reset_global_filters button:hover {
            border-color: #B8911F; background: #FFDC68; color: #273847;
        }
        .st-key-global_filter_toolbar [data-testid="stButtonGroup"] button[aria-pressed="true"] {
            border-color: #238F8A; background: #DCEFED; color: #18364F;
        }
        .st-key-global_filter_toolbar [data-testid="stButtonGroup"] {min-height: 2.4rem;}
        .filter-label {
            color: #667176; font-size: .69rem; font-weight: 650; line-height: 1.2;
            letter-spacing: .02em; margin: 0 0 .3rem .1rem;
        }
        .filter-label-spacer {visibility: hidden;}
        .filter-date {
            display: flex; align-items: center; min-height: 2.4rem; padding: 0 .7rem;
            color: #35434D; background: #FFFFFF; border: 1px solid #D8E1E2;
            border-radius: 0; font-size: .83rem; margin-bottom: 1rem;
        }
        .metric-status {
            display: inline-block; color: #5D666D; background: #F1F4F5;
            border-radius: 999px; padding: .2rem .6rem; margin-bottom: var(--space-content);
            font-size: .82rem; font-weight: 600;
        }
        [data-testid="stMetric"] {
            background: #FFFFFF; border: 1px solid #D8E1E7; border-top: 3px solid #238F8A;
            border-radius: 0; padding: var(--space-content);
            min-height: 6.6rem; height: 100%;
        }
        [data-testid="stMetricValue"] {color: #18364F; font-size: 1.8rem; font-weight: 680;}
        [data-testid="stMetricLabel"] {
            white-space: normal; height: auto; min-height: 2.4rem;
            font-size: .8rem; line-height: 1.35;
        }
        [data-testid="stMetricLabel"] p {
            white-space: normal; overflow: visible; text-overflow: clip;
        }
        :is(.st-key-portal_metrics, .st-key-feedback_metrics,
            .st-key-conversation_signal_metrics, .st-key-operations_metrics,
            .st-key-review_metrics, .st-key-token_metrics,
            .st-key-journey_conversion, .st-key-journey_activity)
        [data-testid="stHorizontalBlock"] {align-items: stretch;}
        :is(.st-key-portal_metrics, .st-key-feedback_metrics,
            .st-key-conversation_signal_metrics, .st-key-operations_metrics,
            .st-key-review_metrics, .st-key-token_metrics,
            .st-key-journey_conversion, .st-key-journey_activity)
        [data-testid="stColumn"] {display: flex; min-width: 0;}
        :is(.st-key-portal_metrics, .st-key-feedback_metrics,
            .st-key-conversation_signal_metrics, .st-key-operations_metrics,
            .st-key-review_metrics, .st-key-token_metrics,
            .st-key-journey_conversion, .st-key-journey_activity)
        [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {width: 100%; height: 100%;}
        .st-key-journey_metrics [data-testid="stHorizontalBlock"] {align-items: stretch;}
        .st-key-journey_metrics > [data-testid="stVerticalBlock"] >
        [data-testid="stElementContainer"] > [data-testid="stHorizontalBlock"] >
        [data-testid="stColumn"] {display: flex; min-width: 0;}
        .st-key-journey_conversion, .st-key-journey_activity {
            width: 100%; height: 100%; padding: .65rem;
            border: 1px solid #D8E1E7; border-radius: 0; background: #FFFFFF;
        }
        .metric-group-label {
            color: #5F6B70; font-size: .72rem; line-height: 1.25;
            font-weight: 700; letter-spacing: .04em; text-transform: uppercase;
            margin: 0 0 var(--space-control) .1rem;
        }
        .st-key-journey_conversion [data-testid="stColumn"]:nth-child(-n+2) {position: relative;}
        .st-key-journey_conversion [data-testid="stColumn"]:nth-child(-n+2)::after {
            content: '→'; position: absolute; right: -.85rem; top: 50%; z-index: 2;
            color: #5D7D81; transform: translateY(-50%);
        }
        .audience-mix {
            display: flex; flex-direction: column; justify-content: center;
            min-height: 13.5rem; padding: .75rem 0 .35rem;
        }
        .audience-row + .audience-row {margin-top: 1.1rem;}
        .audience-row-header {
            display: grid; grid-template-columns: minmax(0, 1fr) auto auto;
            gap: .55rem; align-items: baseline; margin-bottom: .4rem;
        }
        .audience-label {color: #33434A; font-size: .86rem; font-weight: 650;}
        .audience-count {color: #27363D; font-size: 1rem; font-weight: 720;}
        .audience-share {color: #69757A; font-size: .78rem; font-variant-numeric: tabular-nums;}
        .audience-track {height: .72rem; background: #E8EEEE; border-radius: 999px; overflow: hidden;}
        .audience-fill {display: block; height: 100%; border-radius: inherit;}
        .st-key-feedback_explorer button {min-height: 2.15rem; padding: var(--space-control) var(--space-content);}
        .st-key-feedback_explorer [data-testid="stVerticalBlock"] {gap: var(--space-control);}
        @media (min-width: 761px) and (max-width: 1100px) {
            .st-key-global_filter_toolbar [data-testid="stHorizontalBlock"] {
                display: grid !important; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
                gap: .65rem !important; align-items: end;
            }
            .st-key-global_filter_toolbar [data-testid="stColumn"] {
                width: 100% !important; min-width: 0 !important; flex: none !important;
            }
            :is(.st-key-portal_trends, .st-key-portal_patterns,
                .st-key-activity_section, .st-key-entry_section,
                .st-key-needs_top, .st-key-needs_trend,
                .st-key-conversation_characteristics, .st-key-conversation_quality,
                .st-key-operations_reliability, .st-key-token_breakdown)
                [data-testid="stHorizontalBlock"] {
                flex-direction: column;
            }
            :is(.st-key-portal_trends, .st-key-portal_patterns,
                .st-key-activity_section, .st-key-entry_section,
                .st-key-needs_top, .st-key-needs_trend,
                .st-key-conversation_characteristics, .st-key-conversation_quality,
                .st-key-operations_reliability, .st-key-token_breakdown)
                [data-testid="stColumn"] {
                width: 100% !important; flex: 1 1 auto !important;
            }
            .st-key-journey_metrics [data-testid="stHorizontalBlock"]:has(.st-key-journey_conversion) {
                flex-direction: column;
            }
            .st-key-journey_metrics [data-testid="stHorizontalBlock"]:has(.st-key-journey_conversion) >
            [data-testid="stColumn"] {
                width: 100% !important; flex: 1 1 auto !important;
            }
            .st-key-feedback_metrics [data-testid="stHorizontalBlock"],
            .st-key-portal_metrics [data-testid="stHorizontalBlock"],
            .st-key-conversation_signal_metrics [data-testid="stHorizontalBlock"],
            .st-key-operations_metrics [data-testid="stHorizontalBlock"],
            .st-key-review_metrics [data-testid="stHorizontalBlock"],
            .st-key-token_metrics [data-testid="stHorizontalBlock"] {flex-wrap: wrap;}
            .st-key-feedback_metrics [data-testid="stColumn"],
            .st-key-portal_metrics [data-testid="stColumn"],
            .st-key-conversation_signal_metrics [data-testid="stColumn"],
            .st-key-operations_metrics [data-testid="stColumn"],
            .st-key-review_metrics [data-testid="stColumn"],
            .st-key-token_metrics [data-testid="stColumn"] {flex: 1 1 30% !important; width: 30% !important;}
        }
        @media (min-width: 761px) and (max-width: 850px) {
            .st-key-feedback_explorer [data-testid="stHorizontalBlock"] {
                flex-direction: column;
            }
            .st-key-feedback_explorer [data-testid="stColumn"] {
                width: 100% !important; flex: 1 1 auto !important;
            }
        }
        .reason-chip {
            display: inline-block; background: #E7F0F0; color: #214F55;
            border: 1px solid #BFD3D5; border-radius: 999px;
            padding: 0.25rem 0.65rem; margin: 0 0.35rem 0.35rem 0;
            font-size: 0.9rem; font-weight: 600;
        }
        .category-chip {
            display: inline-block; background: #F1F4F5; color: #354B52;
            border: 1px solid #D7E0E2; border-radius: 999px;
            padding: 0.2rem 0.6rem; margin-bottom: 0.4rem;
            font-size: 0.82rem; font-weight: 700;
        }
        /* Main Dashboard: 1440 × 810 Fit-to-Page reference layout.
           Existing visuals and interactions are preserved; only their boxes move or resize. */
        [data-testid="stAppViewContainer"]:has(.st-key-main_report_header) .block-container {
            width: 100%; max-width: none; padding: 1.55rem 12px .2rem;
        }
        [data-testid="stApp"]:has(.st-key-main_report_header) section[data-testid="stSidebar"] {
            width: 232px !important; min-width: 232px !important; max-width: 232px !important;
            flex: 0 0 232px !important;
        }
        [data-testid="stApp"]:has(.st-key-main_report_header) section[data-testid="stSidebar"] > div {
            width: 232px !important;
        }
        @media (min-width: 900px) {
            [data-testid="stAppViewContainer"]:has(.st-key-main_report_header) {
                --main-report-fit: min(
                    1,
                    calc((100vh - 40px) / 810px),
                    calc((100vw - 256px) / 1200px)
                );
            }
            [data-testid="stAppViewContainer"]:has(.st-key-main_report_header)
            .block-container > [data-testid="stVerticalBlock"] {
                width: 1200px; max-width: none !important;
                position: absolute; left: 12px; top: 40px;
                transform: scale(var(--main-report-fit));
                transform-origin: top left;
            }
        }
        [data-testid="stApp"]:has(.st-key-main_report_header) header[data-testid="stHeader"] {
            height: 1.4rem; min-height: 1.4rem;
        }
        [data-testid="stAppViewContainer"]:has(.st-key-main_report_header)
        [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {
            gap: .35rem;
        }
        .st-key-main_report_header {
            display: grid !important; grid-template-columns: 4fr 4.6fr 3.4fr;
            grid-template-rows: 34px 48px; gap: 4px 10px; align-items: center;
        }
        .st-key-main_report_header > :nth-child(1) {grid-column: 1; grid-row: 1;}
        .st-key-main_report_header > :nth-child(2) {grid-column: 2; grid-row: 1;}
        .st-key-main_report_header > :nth-child(3) {grid-column: 3; grid-row: 1; justify-self: end;}
        .st-key-main_report_header > :nth-child(4) {grid-column: 1 / -1; grid-row: 2;}
        .st-key-main_report_header h1 {font-size: 1.45rem !important; padding: 0 !important;}
        .st-key-main_report_header [data-testid="stCaptionContainer"] p {
            font-size: .72rem; line-height: 1.25;
        }
        .st-key-main_report_header .demo-indicator {
            margin: 0; padding: .14rem .45rem; font-size: .66rem; white-space: nowrap;
        }
        .st-key-main_report_header .st-key-global_filter_toolbar {
            height: 48px; padding: .25rem .55rem; margin: 0;
        }
        .st-key-main_report_header .st-key-global_filter_toolbar [data-testid="stHorizontalBlock"] {
            height: 40px; gap: .55rem;
        }
        .st-key-main_report_header .filter-label {font-size: .62rem; margin-bottom: .12rem;}
        .st-key-main_report_header .filter-date,
        .st-key-main_report_header .st-key-global_filter_toolbar [data-testid="stSelectbox"] > div > div,
        .st-key-main_report_header .st-key-global_filter_toolbar [data-testid="stButton"] button,
        .st-key-main_report_header .st-key-global_filter_toolbar [data-testid="stButtonGroup"] {
            min-height: 1.85rem; height: 1.85rem;
        }
        [class*="st-key-main_page_canvas_"] {
            height: 675px; min-height: 675px; display: grid !important;
            grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 5px 10px;
            align-items: stretch; overflow: visible; position: relative;
        }
        [class*="st-key-main_page_canvas_"] > * {min-width: 0; min-height: 0; margin: 0 !important;}
        [class*="st-key-main_page_canvas_"] > [class*="st-key-report_detail_group_"] {
            align-self: end;
        }
        [class*="st-key-main_page_canvas_"] h3 {
            font-size: .96rem !important; line-height: 1.15 !important;
            padding: .12rem 0 0 !important;
        }
        [class*="st-key-main_page_canvas_"] .section-description {
            font-size: .68rem; line-height: 1.2; margin: 0;
        }
        [class*="st-key-main_page_canvas_"] [data-testid="stVerticalBlockBorderWrapper"] > div {
            padding: .42rem .55rem .38rem;
        }
        [class*="st-key-main_page_canvas_"] h4.chart-title {
            font-size: .78rem !important; line-height: 1.15 !important;
        }
        [class*="st-key-main_page_canvas_"] .chart-subtitle,
        [class*="st-key-main_page_canvas_"] [data-testid="stCaptionContainer"] p {
            font-size: .64rem; line-height: 1.2;
        }
        [class*="st-key-main_page_canvas_"] [class*="st-key-chart_card_"] {
            padding: 10px 12px;
            gap: 5px;
        }
        [class*="st-key-main_page_canvas_"] [class*="st-key-chart_card_"] > * {
            flex: 0 0 auto !important;
        }
        [class*="st-key-main_page_canvas_"] .chart-subtitle {
            margin: 0;
        }
        [class*="st-key-main_page_canvas_"] .chart-heading {
            display: grid;
            gap: 3px;
        }
        [class*="st-key-main_page_canvas_"] [class*="st-key-chart_card_"] > :last-child:has([data-testid="stCaptionContainer"]) {
            margin-top: 0;
        }
        [class*="st-key-main_page_canvas_"] [class*="st-key-chart_card_"] > :last-child
        [data-testid="stCaptionContainer"] {
            padding-block: 0;
        }
        [class*="st-key-main_page_canvas_"] h4.summary-heading {
            padding: 0 !important;
        }
        [class*="st-key-main_page_canvas_"] [data-testid="stMetric"] {
            min-height: 56px; padding: 4px 8px;
            gap: 2px;
        }
        [class*="st-key-main_page_canvas_"] [data-testid="stMetricValue"] {font-size: 1.28rem;}
        [class*="st-key-main_page_canvas_"] [data-testid="stMetricLabel"] {
            min-height: 1.45rem; font-size: .68rem; line-height: 1.15;
        }
        [class*="st-key-main_page_canvas_"] [data-testid="stMetricLabel"] p {
            font-size: .75rem; line-height: 1.15;
        }
        [class*="st-key-main_page_canvas_"] [data-testid="stExpander"] summary {
            min-height: 28px; height: 28px; padding: .2rem .45rem;
        }
        [class*="st-key-main_page_canvas_"] [data-testid="stExpander"] summary p {font-size: .68rem;}
        [class*="st-key-main_page_canvas_"] [data-testid="stPlotlyChart"],
        [class*="st-key-main_page_canvas_"] [data-testid="stPlotlyChart"] > div,
        [class*="st-key-main_page_canvas_"] .js-plotly-plot,
        [class*="st-key-main_page_canvas_"] .plot-container,
        [class*="st-key-main_page_canvas_"] .svg-container {max-width: 100%;}
        [class*="st-key-main_page_canvas_"] [data-testid="stHorizontalBlock"],
        [class*="st-key-main_page_canvas_"] [data-testid="stColumn"],
        [class*="st-key-main_page_canvas_"] [data-testid="stColumn"] > [data-testid="stVerticalBlock"],
        [class*="st-key-main_page_canvas_"] [class*="st-key-chart_card_"] {
            min-height: 0 !important; max-height: 100%;
        }
        [class*="st-key-main_page_canvas_"] .summary-insight {
            padding-bottom: .2rem; margin-bottom: .1rem;
        }
        [class*="st-key-main_page_canvas_"] .summary-value {font-size: .9rem; line-height: 1.15;}
        [class*="st-key-main_page_canvas_"] .summary-descriptor,
        [class*="st-key-main_page_canvas_"] .summary-note {font-size: .65rem; line-height: 1.2; margin-top: .1rem;}

        /* Parent Portal Reach */
        .st-key-main_page_canvas_parent_portal_reach {
            grid-template-rows: 18px 66px 23px 302px 18px 190px 28px;
        }
        .st-key-main_page_canvas_parent_portal_reach .st-key-portal_trends [data-testid="stHorizontalBlock"] {
            gap: 10px;
        }
        .st-key-main_page_canvas_parent_portal_reach .st-key-portal_trends [data-testid="stColumn"]:last-child {
            flex: 4 1 0 !important; width: 0 !important;
        }
        .st-key-main_page_canvas_parent_portal_reach .st-key-portal_trends [data-testid="stColumn"]:first-child {
            flex: 8 1 0 !important; width: 0 !important;
        }
        .st-key-main_page_canvas_parent_portal_reach .audience-mix {
            min-height: 0; padding: 10px 0;
        }
        .st-key-main_page_canvas_parent_portal_reach .st-key-portal_actions [class*="st-key-chart_card_"] {
            padding-block: 7px;
        }
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(1) {grid-area: 1 / 1 / 2 / 4;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(2) {grid-area: 1 / 4 / 2 / 13; align-self: center;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(3) {grid-area: 2 / 1 / 3 / 13;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(4) {grid-area: 4 / 1 / 5 / 7;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(5) {grid-area: 3 / 7 / 4 / 10;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(6) {grid-area: 3 / 10 / 4 / 13; align-self: center;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(7) {grid-area: 4 / 7 / 5 / 13;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(8) {grid-area: 5 / 1 / 6 / 4;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(9) {grid-area: 5 / 4 / 6 / 13; align-self: center;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(10) {grid-area: 6 / 1 / 7 / 13;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(11) {grid-area: 7 / 1 / 8 / 7;}
        .st-key-main_page_canvas_parent_portal_reach > :nth-child(12) {grid-area: 7 / 7 / 8 / 13;}

        /* Sprout Usage */
        .st-key-main_page_canvas_sprout_usage {grid-template-rows: 68px 20px 500px 72px;}
        .st-key-main_page_canvas_sprout_usage > :nth-child(1) {grid-area: 1 / 1 / 2 / 13;}
        .st-key-main_page_canvas_sprout_usage > :nth-child(2) {grid-area: 2 / 1 / 3 / 4;}
        .st-key-main_page_canvas_sprout_usage > :nth-child(3) {grid-area: 2 / 4 / 3 / 13; align-self: center;}
        .st-key-main_page_canvas_sprout_usage > :nth-child(4) {grid-area: 3 / 1 / 4 / 13;}
        .st-key-main_page_canvas_sprout_usage > :nth-child(5) {grid-area: 4 / 1 / 5 / 7;}
        .st-key-main_page_canvas_sprout_usage > :nth-child(6) {grid-area: 4 / 7 / 5 / 13;}

        /* Entry & Journey */
        .st-key-main_page_canvas_entry_journey {grid-template-rows: 130px 18px 28px 425px 54px;}
        .st-key-main_page_canvas_entry_journey > :nth-child(1) {grid-area: 2 / 1 / 3 / 4;}
        .st-key-main_page_canvas_entry_journey > :nth-child(2) {grid-area: 3 / 1 / 4 / 4;}
        .st-key-main_page_canvas_entry_journey > :nth-child(3) {grid-area: 4 / 1 / 5 / 4;}
        .st-key-main_page_canvas_entry_journey > :nth-child(4) {grid-area: 1 / 1 / 2 / 3;}
        .st-key-main_page_canvas_entry_journey > :nth-child(5) {grid-area: 1 / 3 / 2 / 5; align-self: center;}
        .st-key-main_page_canvas_entry_journey > :nth-child(6) {grid-area: 1 / 5 / 2 / 13;}
        .st-key-main_page_canvas_entry_journey > :nth-child(7) {grid-area: 2 / 4 / 3 / 8;}
        .st-key-main_page_canvas_entry_journey > :nth-child(8) {grid-area: 3 / 4 / 4 / 8;}
        .st-key-main_page_canvas_entry_journey > :nth-child(9) {grid-area: 4 / 4 / 5 / 8;}
        .st-key-main_page_canvas_entry_journey > :nth-child(10) {grid-area: 2 / 8 / 3 / 13;}
        .st-key-main_page_canvas_entry_journey > :nth-child(11) {grid-area: 3 / 8 / 4 / 13;}
        .st-key-main_page_canvas_entry_journey > :nth-child(12) {grid-area: 4 / 8 / 5 / 13;}
        .st-key-main_page_canvas_entry_journey > :nth-child(13) {grid-area: 5 / 1 / 6 / 13;}
        .st-key-main_page_canvas_entry_journey .st-key-chart_card_entry_performance .chart-subtitle {
            margin-bottom: .48rem;
        }

        /* Topics & Trends */
        .st-key-main_page_canvas_topics_trends {grid-template-rows: 18px 18px 535px 89px;}
        .st-key-main_page_canvas_topics_trends > :nth-child(1) {grid-area: 1 / 1 / 2 / 7;}
        .st-key-main_page_canvas_topics_trends > :nth-child(2) {grid-area: 2 / 1 / 3 / 7;}
        .st-key-main_page_canvas_topics_trends > :nth-child(3) {grid-area: 3 / 1 / 4 / 7;}
        .st-key-main_page_canvas_topics_trends > :nth-child(4) {grid-area: 1 / 7 / 2 / 13;}
        .st-key-main_page_canvas_topics_trends > :nth-child(5) {grid-area: 2 / 7 / 3 / 13;}
        .st-key-main_page_canvas_topics_trends > :nth-child(6) {grid-area: 3 / 7 / 4 / 13;}
        .st-key-main_page_canvas_topics_trends > :nth-child(7) {grid-area: 4 / 1 / 5 / 5;}
        .st-key-main_page_canvas_topics_trends > :nth-child(8) {grid-area: 4 / 5 / 5 / 9;}
        .st-key-main_page_canvas_topics_trends > :nth-child(9) {grid-area: 4 / 9 / 5 / 13;}

        /* Repeated Questions */
        .st-key-main_page_canvas_repeated_questions {grid-template-rows: 68px 20px 500px 72px;}
        .st-key-main_page_canvas_repeated_questions > :nth-child(1) {grid-area: 1 / 1 / 2 / 13;}
        .st-key-main_page_canvas_repeated_questions > :nth-child(2) {grid-area: 2 / 1 / 3 / 4;}
        .st-key-main_page_canvas_repeated_questions > :nth-child(3) {grid-area: 2 / 4 / 3 / 13; align-self: center;}
        .st-key-main_page_canvas_repeated_questions > :nth-child(4) {grid-area: 3 / 1 / 4 / 13;}
        .st-key-main_page_canvas_repeated_questions > :nth-child(5) {grid-area: 4 / 1 / 5 / 7;}
        .st-key-main_page_canvas_repeated_questions > :nth-child(6) {grid-area: 4 / 7 / 5 / 13;}

        /* Feedback Overview */
        .st-key-main_page_canvas_feedback_overview {grid-template-rows: 68px 32px 478px 82px;}
        .st-key-main_page_canvas_feedback_overview > :nth-child(1) {grid-area: 1 / 1 / 2 / 13;}
        .st-key-main_page_canvas_feedback_overview > :nth-child(2) {grid-area: 2 / 1 / 3 / 4;}
        .st-key-main_page_canvas_feedback_overview > :nth-child(3) {grid-area: 2 / 4 / 3 / 7; align-self: center;}
        .st-key-main_page_canvas_feedback_overview > :nth-child(4) {grid-area: 3 / 1 / 4 / 7;}
        .st-key-main_page_canvas_feedback_overview > :nth-child(5) {grid-area: 2 / 7 / 3 / 13; align-self: center;}
        .st-key-main_page_canvas_feedback_overview > :nth-child(6) {grid-area: 3 / 7 / 4 / 13;}
        .st-key-main_page_canvas_feedback_overview > :nth-child(7) {grid-area: 4 / 1 / 5 / 13;}

        /* Explore Feedback Cases */
        .st-key-main_page_canvas_explore_feedback_cases {grid-template-rows: 600px 70px;}
        .st-key-main_page_canvas_explore_feedback_cases > :nth-child(1) {grid-area: 1 / 1 / 2 / 13;}
        .st-key-main_page_canvas_explore_feedback_cases > :nth-child(2) {grid-area: 2 / 1 / 3 / 13;}

        /* Operations & AI Quality */
        .st-key-main_page_canvas_operations_ai_quality {
            grid-template-rows: 22px 18px 18px 65px 195px 25px 65px 199px 28px;
        }
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(1) {grid-area: 1 / 1 / 2 / 4;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(2) {grid-area: 1 / 4 / 2 / 13; align-self: center;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(3) {grid-area: 2 / 1 / 3 / 6;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(4) {grid-area: 3 / 1 / 4 / 6;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(5) {grid-area: 4 / 1 / 5 / 6;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(6) {grid-area: 5 / 1 / 9 / 6;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(7) {grid-area: 9 / 1 / 10 / 6;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(8) {grid-area: 2 / 6 / 3 / 13;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(9) {grid-area: 3 / 6 / 4 / 13;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(10) {grid-area: 4 / 6 / 5 / 13;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(11) {grid-area: 5 / 6 / 6 / 13;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(12) {grid-area: 6 / 6 / 7 / 9;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(13) {grid-area: 6 / 9 / 7 / 13; align-self: center;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(14) {grid-area: 7 / 6 / 8 / 13;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(15) {grid-area: 8 / 6 / 9 / 13;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(16) {grid-area: 9 / 6 / 10 / 10;}
        .st-key-main_page_canvas_operations_ai_quality > :nth-child(17) {grid-area: 9 / 10 / 10 / 13;}
        .st-key-main_page_canvas_operations_ai_quality .st-key-token_breakdown [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {
            flex: 62 1 0 !important; width: 0 !important;
        }
        .st-key-main_page_canvas_operations_ai_quality .st-key-token_breakdown [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
            flex: 38 1 0 !important; width: 0 !important;
        }
        .st-key-main_page_canvas_operations_ai_quality .st-key-chart_card_processing_breakdown {
            gap: 3px;
            padding-block: 8px;
        }

        .st-key-main_detail_mode .st-key-main_report_view {
            display: none;
        }
        .st-key-main_detail_body {
            background: #FFFFFF;
        }
        .st-key-main_bookmarks [data-testid="stHorizontalBlock"] {gap: 8px;}
        .st-key-main_bookmarks button {min-height: 30px; padding: 2px 14px;}
        .st-key-main_bookmarks button[kind="primary"] {
            background: #24476A; border-color: #24476A; color: #fff;
        }
        .st-key-main_traceability_view {
            height: 675px !important;
            min-height: 675px;
            display: grid !important;
            grid-template-rows: 54px minmax(0, 1fr) 320px;
            grid-template-columns: minmax(0, 1fr);
        }
        .st-key-main_traceability_view > :last-child {
            grid-row: 3;
        }
        [class*="st-key-report_detail_open_"] button {
            min-height: 28px;
            padding: 2px 9px;
            justify-content: flex-start;
        }
        [class*="st-key-report_detail_open_"] button p {
            font-size: .75rem;
        }
        @media (max-height: 800px) {
            [data-testid="stApp"]:has(.st-key-main_report_header) [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
                gap: 6px;
            }
            [data-testid="stApp"]:has(.st-key-main_report_header) [data-testid="stSidebar"] .nav-group {
                margin: 4px 0 0;
            }
            [data-testid="stApp"]:has(.st-key-main_report_header) [data-testid="stSidebar"]
            [data-testid="stElementContainer"]:has(.nav-group) {
                min-height: 18px;
            }
            [data-testid="stApp"]:has(.st-key-main_report_header) [data-testid="stSidebar"] .workspace-title {
                margin-bottom: .6rem;
            }
            [data-testid="stApp"]:has(.st-key-main_report_header) [data-testid="stSidebar"] button {
                min-height: 2rem;
            }
        }
        @media (max-width: 899px) {
            [class*="st-key-main_page_canvas_"] {height: auto; min-height: 0; display: flex !important; overflow: visible;}
            .st-key-main_report_header {display: flex !important;}
        }
        @media (max-width: 760px) {
            [data-testid="stHorizontalBlock"] {
                flex-direction: column; gap: var(--space-section) !important;
            }
            [data-testid="stColumn"] {
                width: 100% !important; flex: 1 1 auto !important;
            }
            :is(.st-key-journey_metrics, .st-key-feedback_metrics, .st-key-portal_metrics,
                .st-key-conversation_signal_metrics, .st-key-operations_metrics,
                .st-key-review_metrics, .st-key-token_metrics) [data-testid="stHorizontalBlock"] {
                gap: var(--space-content) !important;
            }
            .st-key-journey_metrics [data-testid="stColumn"]::after {display: none;}
            .block-container {padding-left: var(--space-heading); padding-right: var(--space-heading);}
            .st-key-global_filter_toolbar [data-testid="stHorizontalBlock"] {
                display: grid !important;
                grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
                gap: .65rem !important; align-items: end;
            }
            .st-key-global_filter_toolbar [data-testid="stColumn"] {
                width: 100% !important; min-width: 0 !important; flex: none !important;
            }
            .st-key-global_filter_toolbar [data-testid="stButtonGroup"] {min-width: 0;}
        }
        .st-key-main_page_canvas_integrated {
            display: flex !important; flex-direction: column; gap: 8px;
        }
        .st-key-main_page_canvas_integrated [data-testid="stVerticalBlock"] {gap: 5px;}
        .st-key-main_page_canvas_integrated [data-testid="stMetric"] {min-height: 48px;}
        .st-key-main_page_canvas_integrated [data-testid="stMetricValue"] {font-size: 1.1rem;}
        .st-key-main_page_canvas_integrated .st-key-conversation_characteristics {height: 137px;}
        .st-key-integrated_usage {height: 232px; flex: 0 0 232px !important;}
        .st-key-integrated_journey {height: 398px; flex: 0 0 398px !important; display: grid !important;
            grid-template-columns: 3fr 4fr 5fr; grid-template-rows: 85px 303px; gap: 8px;}
        .st-key-integrated_journey > :nth-child(1) {grid-area: 1 / 1 / 3 / 2;}
        .st-key-integrated_journey > :nth-child(2) {grid-area: 1 / 2 / 2 / 4;}
        .st-key-integrated_journey > :nth-child(3) {grid-area: 2 / 2 / 3 / 3;}
        .st-key-integrated_journey > :nth-child(4) {grid-area: 2 / 3 / 3 / 4;}
        .st-key-integrated_journey .st-key-journey_conversion,
        .st-key-integrated_journey .st-key-journey_activity {padding: 4px;}
        .st-key-integrated_journey [data-testid="stMetric"] {height: auto !important;}
        .st-key-integrated_journey .st-key-activity_section [data-testid="stHorizontalBlock"],
        .st-key-integrated_journey .st-key-entry_section [data-testid="stHorizontalBlock"] {
            flex-direction: column;
        }
        .st-key-integrated_journey :is(.st-key-activity_section,.st-key-entry_section) [data-testid="stColumn"] {
            width:100% !important; flex:auto !important;
        }
        .st-key-integrated_journey :is(.st-key-activity_section,.st-key-entry_section) [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {
            height: auto !important;
        }
        .st-key-integrated_topics, .st-key-integrated_recurring {height: 630px;}
        .st-key-integrated_recurring .st-key-repeated_analysis [data-testid="stHorizontalBlock"] {
            flex-direction: column;
        }
        .st-key-integrated_recurring .st-key-repeated_analysis [data-testid="stColumn"] {
            width: 100% !important; flex: auto !important;
        }
        .st-key-integrated_topics .st-key-needs_trend [data-testid="stHorizontalBlock"] {
            flex-direction: column;
        }
        .st-key-integrated_topics .st-key-needs_trend [data-testid="stColumn"] {
            flex: auto !important; width: 100% !important;
        }
        .st-key-integrated_topics .st-key-needs_trend [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {
            height: auto !important;
        }
        .st-key-integrated_feedback, .st-key-integrated_cases {height: 630px;}
        .st-key-integrated_cases .st-key-feedback_explorer > [data-testid="stHorizontalBlock"] {
            flex-direction: column;
        }
        .st-key-integrated_cases .st-key-feedback_explorer [data-testid="stColumn"] {
            width: 100% !important; flex: auto !important;
        }
        .st-key-integrated_cases .st-key-feedback_explorer > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {
            max-height: 170px; overflow: auto;
        }
        .st-key-integrated_cases .st-key-feedback_case_list {height: 380px !important;}
        </style>
        """,
        unsafe_allow_html=True,
    )
    section, page = render_sidebar_navigation()
    if section == "Beta Testing":
        render_beta_testing()
        return
    # Streamlit removes widget state when a widget leaves the mounted view.
    # Retain the filter values when switching display-only views.
    for key in ("needs_trend_topic", "repeated_selected", "engagement_entry_points",
                "engagement_trend_mode", "portal_usage_mode", "portal_activity_mode"):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]
    tables = load_dashboard_tables(dashboard_data_root())
    with st.container(key="main_report_header"):
        filters = render_report_header(page, tables)
    page_key = re.sub(r"[^a-z0-9]+", "_", page.lower()).strip("_")
    detail = st.session_state.get("main_report_detail")
    with st.container(key="main_detail_mode" if detail else "main_default_mode"):
        destination = None
        if detail:
            traceability = detail[0] == "Metric traceability"
            with st.container(key="main_traceability_view" if traceability else "main_evidence_view"):
                title, action = st.columns([4, 1], vertical_alignment="center")
                title.subheader(detail[0])
                action.button("Back to overview", on_click=_set_report_detail, args=(None,), width="stretch")
                destination = st.container(height=320 if traceability else 580,
                                           border=True, key="main_detail_body")
        token = _detail_destination.set(destination)
        try:
            with st.container(key="main_report_view"):
                integrated = REPORT_FOR_VIEW[page] in {"Sprout Usage & Journey", "Parent Needs", "Feedback & Quality"}
                with st.container(key="main_page_canvas_integrated" if integrated else f"main_page_canvas_{page_key}"):
                    if integrated:
                        render_integrated_report(page, tables, filters)
                    elif page == "Parent Portal Reach":
                        render_engagement_page(tables, filters, view="portal")
                    elif page == "Sprout Usage":
                        render_conversation_signals(tables, filters)
                    elif page == "Entry & Journey":
                        render_engagement_page(tables, filters, view="journey")
                    elif page == "Topics & Trends":
                        render_parent_needs_page(tables, filters)
                    elif page == "Repeated Questions":
                        render_repeated_questions_page(tables, filters)
                    elif page == "Feedback Overview":
                        render_quality_page(tables, filters, "Feedback Overview")
                    elif page == "Explore Feedback Cases":
                        render_quality_page(tables, filters, "Explore Feedback Cases")
                    elif page == "Operations & AI Quality":
                        render_operations_page(tables, filters)
                    if not integrated:
                        render_metric_traceability(page)
        finally:
            _detail_destination.reset(token)


if __name__ == "__main__":
    if os.environ.get("SPROUT_LEGACY_UI") == "1":
        main()
    else:
        import sys
        from src.business_report import render_application
        render_application(sys.modules[__name__])
