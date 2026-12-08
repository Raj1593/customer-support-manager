"""Streamlit frontend. All data access goes through the FastAPI REST API."""
import os
from datetime import datetime

import pandas as pd
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT = 10
PRIORITIES = ["Low", "Medium", "High", "Critical"]
STATUSES = ["Open", "In Progress", "Resolved"]

st.set_page_config(page_title="Support Desk", page_icon="🎫", layout="wide")
st.title("🎫 Customer Support Ticket Manager")
st.caption("Manage customer issues, priorities and resolution progress.")


def api_request(method: str, path: str, **kwargs):
    """Call the backend and return decoded JSON; raise readable errors."""
    try:
        response = requests.request(
            method, f"{API_BASE_URL}{path}", timeout=REQUEST_TIMEOUT, **kwargs
        )
        if not response.ok:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            raise RuntimeError(f"API returned HTTP {response.status_code}: {detail}")
        if response.status_code == 204 or not response.content:
            return None
        return response.json()
    except requests.ConnectionError as exc:
        raise RuntimeError(
            f"Cannot connect to the backend at {API_BASE_URL}. Start FastAPI in another terminal."
        ) from exc
    except requests.Timeout as exc:
        raise RuntimeError("The backend did not respond in time. Please try again.") from exc


def load_tickets():
    return api_request("GET", "/tickets")


def show_error(error: Exception) -> None:
    st.error(str(error))


with st.sidebar:
    st.header("Navigation")
    page = st.radio("Go to", ["Dashboard", "Create Ticket", "View Tickets"])
    st.divider()
    st.caption(f"Backend: {API_BASE_URL}")
    if st.button("Check backend health", use_container_width=True):
        try:
            health_data = api_request("GET", "/health")
            st.success(f"Backend: {health_data['status']}")
        except RuntimeError as error:
            show_error(error)

if page == "Dashboard":
    st.subheader("Dashboard overview")
    try:
        tickets = load_tickets()
        stats = api_request("GET", "/tickets/stats/summary")
        metric_cols = st.columns(5)
        metric_labels = [
            ("Total tickets", "total"), ("Open", "open"),
            ("In progress", "in_progress"), ("Resolved", "resolved"),
            ("High priority", "high_priority"),
        ]
        for column, (label, key) in zip(metric_cols, metric_labels):
            column.metric(label, stats[key])

        left, right = st.columns(2)
        status_counts = {value: sum(t["status"] == value for t in tickets) for value in STATUSES}
        priority_counts = {value: sum(t["priority"] == value for t in tickets) for value in PRIORITIES}
        with left:
            st.markdown("#### Tickets by status")
            st.bar_chart(pd.Series(status_counts, name="Tickets"))
        with right:
            st.markdown("#### Tickets by priority")
            st.bar_chart(pd.Series(priority_counts, name="Tickets"))
        st.markdown("#### Recent tickets")
        if tickets:
            recent = sorted(tickets, key=lambda item: item["id"], reverse=True)[:5]
            st.dataframe(pd.DataFrame(recent)[["id", "customer_name", "subject", "priority", "status", "created_at"]], use_container_width=True, hide_index=True)
        else:
            st.info("No tickets yet. Create your first ticket to get started.")
    except (RuntimeError, KeyError) as error:
        show_error(error)

elif page == "Create Ticket":
    st.subheader("Create a support ticket")
    with st.form("create_ticket_form", clear_on_submit=True):
        customer_name = st.text_input("Customer name *", max_chars=120)
        subject = st.text_input("Subject *", max_chars=200)
        description = st.text_area("Description *", max_chars=5000, height=140)
        priority = st.selectbox("Priority", PRIORITIES, index=1)
        submitted = st.form_submit_button("Create ticket", type="primary")
    if submitted:
        if not customer_name.strip() or not subject.strip() or not description.strip():
            st.warning("Please complete all required fields.")
        else:
            try:
                created = api_request("POST", "/tickets", json={
                    "customer_name": customer_name,
                    "subject": subject,
                    "description": description,
                    "priority": priority,
                })
                st.success(f"Ticket #{created['id']} created successfully.")
                st.json(created)
            except RuntimeError as error:
                show_error(error)

elif page == "View Tickets":
    st.subheader("Manage tickets")
    try:
        all_tickets = load_tickets()
        search = st.text_input("Search customer or subject")
        filter_col1, filter_col2 = st.columns(2)
        with filter_col1:
            priority_filter = st.selectbox("Priority filter", ["All"] + PRIORITIES)
        with filter_col2:
            status_filter = st.selectbox("Status filter", ["All"] + STATUSES)

        tickets = all_tickets
        if search.strip():
            term = search.strip().casefold()
            tickets = [t for t in tickets if term in t["customer_name"].casefold() or term in t["subject"].casefold()]
        if priority_filter != "All":
            tickets = [t for t in tickets if t["priority"] == priority_filter]
        if status_filter != "All":
            tickets = [t for t in tickets if t["status"] == status_filter]

        st.caption(f"Showing {len(tickets)} of {len(all_tickets)} tickets")
        if tickets:
            table_rows = [{
                "ID": t["id"], "Customer": t["customer_name"], "Subject": t["subject"],
                "Priority": t["priority"], "Status": t["status"], "Created": t["created_at"],
            } for t in tickets]
            st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No tickets match the selected filters.")

        st.divider()
        st.markdown("#### Ticket details and actions")
        if all_tickets:
            selected_id = st.selectbox("Select ticket ID", [t["id"] for t in all_tickets])
            selected = api_request("GET", f"/tickets/{selected_id}")
            st.write(f"**{selected['customer_name']} — {selected['subject']}**")
            st.write(selected["description"])
            st.caption(f"Created: {selected['created_at']}")

            with st.form(f"update_ticket_{selected_id}"):
                new_status = st.selectbox("Update status", STATUSES, index=STATUSES.index(selected["status"]))
                new_priority = st.selectbox("Update priority", PRIORITIES, index=PRIORITIES.index(selected["priority"]))
                update_submitted = st.form_submit_button("Save changes")
            if update_submitted:
                try:
                    updated = api_request("PUT", f"/tickets/{selected_id}", json={"status": new_status, "priority": new_priority})
                    st.success(f"Ticket #{updated['id']} updated.")
                    st.rerun()
                except RuntimeError as error:
                    show_error(error)

            with st.expander("Delete this ticket"):
                st.warning("Deleting a ticket permanently removes it from the database.")
                confirm_delete = st.checkbox("I understand this action cannot be undone.", key=f"confirm_delete_{selected_id}")
                if st.button("Delete ticket", type="secondary", disabled=not confirm_delete):
                    try:
                        result = api_request("DELETE", f"/tickets/{selected_id}")
                        st.success(result["message"])
                        st.rerun()
                    except RuntimeError as error:
                        show_error(error)
        else:
            st.info("Create a ticket before using ticket actions.")
    except (RuntimeError, KeyError, ValueError) as error:
        show_error(error)

st.divider()
st.caption("Customer Support Ticket Manager · Learning project")
