#################### SETUP ####################
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))                   # lets "streamlit run ui/app.py" find the core package

import pandas as pd
import streamlit as st

from core.query_engine import QueryEngine

CSV = os.environ.get("MINIDB_CSV", str(ROOT / "data" / "dataset.csv"))
EDGES = os.environ.get("MINIDB_EDGES", str(ROOT / "data" / "edges.csv"))

COLUMNS = ["user_id", "name", "job_title", "company", "city", "years_experience", "salary"]
INDEXED = ["user_id", "salary", "years_experience"]
RANGE_FIELDS = ["salary", "years_experience", "user_id"]
RANGE_DEFAULTS = {"salary": (50000, 50500), "years_experience": (5, 10), "user_id": (1000, 2000)}

st.set_page_config(page_title="MiniDB", layout="wide")


#################### HELPERS ####################
@st.cache_resource(show_spinner="Loading the data and building the indexes (1-2 minutes for 1M records)...")
def load_engine():
    """Built once per server run, then shared by every interaction"""
    return QueryEngine(CSV, EDGES)


def timed(function, *args, **kwargs):
    """Returns (result, milliseconds)"""
    start = time.perf_counter()
    result = function(*args, **kwargs)
    return result, (time.perf_counter() - start) * 1000


def show_records(records):
    if records:
        st.dataframe(pd.DataFrame(records)[COLUMNS], hide_index=True)
    else:
        st.info("No records found.")


engine = load_engine()


#################### PAGES ####################
def page_search():
    st.header("Search")
    field = st.selectbox("Field", INDEXED, key="search_field")
    value = st.number_input("Value", value=1, step=1, key="search_value")
    if st.button("Search", key="search_btn"):
        if field == "user_id":
            records, ms = timed(engine.search, int(value))
        else:
            records, ms = timed(engine.search_by, field, int(value))
        st.caption(f"{len(records):,} match(es) in {ms:.2f} ms (showing at most 100)")
        show_records(records[:100])


def page_range():
    st.header("Range query")
    field = st.selectbox("Field", RANGE_FIELDS, key="range_field")
    low_default, high_default = RANGE_DEFAULTS[field]
    left, middle, right = st.columns(3)
    low = left.number_input("From (inclusive)", value=low_default, step=1, key=f"range_low_{field}")
    high = middle.number_input("To (inclusive)", value=high_default, step=1, key=f"range_high_{field}")
    limit = right.number_input("Show the first", min_value=1, max_value=1000, value=100, step=10, key="range_limit")
    compare = st.checkbox("Also time a plain scan of all records, for comparison", key="range_compare")
    if st.button("Run query", key="range_btn"):
        (total, records), ms = timed(engine.range_query, field, int(low), int(high), int(limit))
        st.caption(f"{total:,} match(es) in {ms:.2f} ms with the AVL index")
        if compare:
            scan_total, scan_ms = timed(
                lambda: sum(1 for r in engine.storage.records.values() if low <= r[field] <= high))
            st.caption(f"Plain scan: {scan_total:,} match(es) in {scan_ms:.2f} ms "
                       f"({scan_ms / max(ms, 1e-6):,.0f}x slower)")
        show_records(records)


def page_edit():
    st.header("Insert, update, delete")
    insert_tab, update_tab, delete_tab = st.tabs(["Insert", "Update", "Delete"])

    with insert_tab:
        name = st.text_input("Name", key="ins_name")
        job_title = st.text_input("Job title", key="ins_job")
        company = st.text_input("Company", key="ins_company")
        city = st.text_input("City", key="ins_city")
        years = st.number_input("Years of experience", min_value=0, max_value=60, value=3, step=1, key="ins_years")
        salary = st.number_input("Salary", min_value=0, value=50000, step=1000, key="ins_salary")
        if st.button("Insert", key="ins_btn"):
            try:
                record = engine.insert({"name": name, "job_title": job_title, "company": company, "city": city,
                                        "years_experience": int(years), "salary": int(salary)})
                st.success(f"Inserted user {record['user_id']}")
            except ValueError as error:
                st.error(str(error))

    with update_tab:
        user_id = st.number_input("User id", min_value=1, value=1, step=1, key="upd_id")
        field = st.selectbox("Field to change", [c for c in COLUMNS if c != "user_id"], key="upd_field")
        if field in ("years_experience", "salary"):
            new_value = int(st.number_input("New value", value=0, step=1, key="upd_number"))
        else:
            new_value = st.text_input("New value", key="upd_text")
        if st.button("Update", key="upd_btn"):
            try:
                record = engine.update(int(user_id), **{field: new_value})
                if record is None:
                    st.warning("No such user.")
                else:
                    st.success("Updated:")
                    show_records([record])
            except ValueError as error:
                st.error(str(error))

    with delete_tab:
        user_id = st.number_input("User id", min_value=1, value=1, step=1, key="del_id")
        if st.button("Delete", key="del_btn"):
            record = engine.delete(int(user_id))
            if record is None:
                st.warning("No such user.")
            else:
                st.success("Deleted (and removed from every index and from all connections):")
                show_records([record])


def page_graph():
    st.header("Connections")
    tabs = st.tabs(["Connections of a user", "Shortest path", "Most connected", "Components", "Connect users"])

    with tabs[0]:
        user_id = st.number_input("User id", min_value=1, value=1, step=1, key="con_id")
        if st.button("Show connections", key="con_btn"):
            if not engine.search(int(user_id)):
                st.warning("No such user.")
            else:
                records, ms = timed(engine.connections, int(user_id))
                st.caption(f"{len(records)} connection(s) in {ms:.2f} ms")
                show_records(records)

    with tabs[1]:
        left, right = st.columns(2)
        start = left.number_input("From user id", min_value=1, value=1, step=1, key="path_from")
        goal = right.number_input("To user id", min_value=1, value=2, step=1, key="path_to")
        st.caption("Breadth-first search; on the full dataset it can take a few seconds.")
        if st.button("Find shortest path", key="path_btn"):
            path, ms = timed(engine.shortest_path, int(start), int(goal))
            if path is None:
                st.warning(f"No chain of connections found (or an unknown user), searched in {ms:.0f} ms.")
            else:
                chain = " → ".join(f"{r['name']} ({r['user_id']})" for r in path)
                st.success(f"{len(path) - 1} hop(s), found in {ms:.0f} ms: {chain}")
                show_records(path)

    with tabs[2]:
        k = st.number_input("How many users", min_value=1, max_value=100, value=10, step=1, key="top_k")
        if st.button("Show most connected", key="top_btn"):
            top, ms = timed(engine.top_connected, int(k))
            st.caption(f"Computed in {ms:.0f} ms")
            if top:
                table = pd.DataFrame([{"connections": degree, **record} for record, degree in top])
                st.dataframe(table[["connections"] + COLUMNS], hide_index=True)

    with tabs[3]:
        st.caption("Iterative depth-first search over the whole graph; takes several seconds on 1M users.")
        if st.button("Compute components", key="comp_btn"):
            sizes, ms = timed(engine.components)
            first, second, third = st.columns(3)
            first.metric("Components", f"{len(sizes):,}")
            second.metric("Largest component", f"{sizes[0]:,} users")
            third.metric("Users with no connection", f"{sum(1 for s in sizes if s == 1):,}")
            st.caption(f"Computed in {ms / 1000:.1f} s")

    with tabs[4]:
        left, right = st.columns(2)
        first_id = left.number_input("First user id", min_value=1, value=1, step=1, key="link_a")
        second_id = right.number_input("Second user id", min_value=1, value=2, step=1, key="link_b")
        connect_col, disconnect_col = st.columns(2)
        if connect_col.button("Connect", key="link_btn"):
            try:
                engine.connect(int(first_id), int(second_id))
                st.success("Connected.")
            except ValueError as error:
                st.error(str(error))
        if disconnect_col.button("Disconnect", key="unlink_btn"):
            engine.disconnect(int(first_id), int(second_id))
            st.success("Done (nothing happens if they weren't connected).")


def page_analytics():
    st.header("Analytics")
    summary_tab, top_tab, group_tab = st.tabs(["Summary", "Top-K", "By group"])

    with summary_tab:
        field = st.selectbox("Field", ["salary", "years_experience"], key="sum_field")
        if st.button("Compute", key="sum_btn"):
            (low, high), min_max_ms = timed(engine.analytics.min_max, field)
            average, average_ms = timed(engine.analytics.average, field)
            median, median_ms = timed(engine.analytics.median, field)
            columns = st.columns(4)
            columns[0].metric("Min", f"{low:,}")
            columns[1].metric("Max", f"{high:,}")
            columns[2].metric("Average", f"{average:,.1f}")
            columns[3].metric("Median", f"{median:,.1f}")
            st.caption(f"min/max {min_max_ms:.2f} ms (AVL index), average {average_ms:.0f} ms (scan), "
                       f"median {median_ms:.0f} ms (walk over the AVL index)")

    with top_tab:
        field = st.selectbox("Field", ["salary", "years_experience"], key="topk_field")
        k = st.number_input("How many", min_value=1, max_value=100, value=10, step=1, key="topk_k")
        if st.button("Show top", key="topk_btn"):
            records, ms = timed(engine.analytics.top_k, field, int(k))
            st.caption(f"{ms:.2f} ms (walks down the AVL index from the maximum)")
            show_records(records)

    with group_tab:
        left, right = st.columns(2)
        group_field = left.selectbox("Group by", ["job_title", "company", "city"], key="grp_group")
        value_field = right.selectbox("Statistics of", ["salary", "years_experience"], key="grp_value")
        if st.button("Compute", key="grp_btn"):
            stats, ms = timed(engine.analytics.group_stats, group_field, value_field)
            st.caption(f"{len(stats):,} groups in {ms / 1000:.1f} s, highest median first")
            st.dataframe(pd.DataFrame(stats), hide_index=True)


#################### LAYOUT ####################
PAGES = {
    "Search": page_search,
    "Range query": page_range,
    "Insert / update / delete": page_edit,
    "Connections": page_graph,
    "Analytics": page_analytics,
}

st.title("MiniDB")
st.sidebar.metric("Users", f"{len(engine.storage.records):,}")
PAGES[st.sidebar.radio("Operation", list(PAGES))]()
