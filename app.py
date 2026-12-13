"""Streamlit GUI.  Run with:  streamlit run app.py"""
import pandas as pd
import streamlit as st
import analytics as an
import auth
import complaints as cm
import text_analysis as ta
from db import BACKEND, fetch_all, fetch_one

st.set_page_config(page_title="Student Complaint System", page_icon="🎓", layout="wide")


@st.cache_resource
def ensure_ready():
    """Cloud demo (SQLite): create tables and load sample data on first run."""
    if BACKEND == "sqlite":
        from db import init_db
        init_db()
        if not fetch_one("SELECT id FROM users LIMIT 1"):
            import seed
            seed.main()


ensure_ready()


def dept_map():
    return {d["name"]: d["id"] for d in fetch_all("SELECT * FROM departments ORDER BY name")}


def show_errors(errors):
    for e in errors:
        st.error(e)


# ---------------------------------------------------------------- Login / Register
def login_page():
    st.title("🎓 University Student Feedback, Complaint & Service Quality Management System")
    tab1, tab2 = st.tabs(["Login", "Student Registration"])
    with tab1:
        lid = st.text_input("Login ID (Student ID / Staff ID)")
        pw = st.text_input("Password", type="password")
        if st.button("Login"):
            user = auth.login(lid.strip(), pw)
            if user:
                st.session_state.user = user
                st.rerun()
            else:
                st.error("Login refused: wrong password or unknown user.")
    with tab2:
        with st.form("register"):
            sid = st.text_input("Student ID (e.g. 01-136252-018)")
            name = st.text_input("Full name")
            email = st.text_input("Email (optional)")
            pw = st.text_input("Password", type="password")
            if st.form_submit_button("Register"):
                ok, msgs = auth.add_user(sid, name, email, pw, "Student")
                if ok:
                    st.success(msgs[0])
                else:
                    show_errors(msgs)


# ---------------------------------------------------------------- Shared: detail view
def show_detail(row):
    st.subheader(f"{row['ref_no']} - {row['subject']}")
    c1, c2, c3 = st.columns(3)
    c1.write(f"**Status:** {row['status']}"); c1.write(f"**Type:** {row['kind']}")
    c2.write(f"**Category:** {row['category']}"); c2.write(f"**Department:** {row['department']}")
    c3.write(f"**Assigned to:** {row['assigned_to'] or '-'}"); c3.write(f"**Submitted:** {row['created_at']:%Y-%m-%d %H:%M}")
    st.info(row["description"])
    r = cm.responses(int(row["id"]))
    st.markdown("**Staff responses**")
    if r.empty:
        st.caption("No responses yet.")
    else:
        st.dataframe(r, width='stretch', hide_index=True)
    st.markdown("**Status history**")
    st.dataframe(cm.history(int(row["id"])), width='stretch', hide_index=True)


def pick_complaint(df, key):
    ref = st.selectbox("Open complaint", df["ref_no"].tolist(), key=key)
    return df[df.ref_no == ref].iloc[0]


# ---------------------------------------------------------------- Student pages
def student_submit(user):
    st.header("Submit Complaint / Feedback / Suggestion")
    depts = dept_map()
    with st.form("submit", clear_on_submit=True):
        kind = st.selectbox("Type", cm.KINDS)
        subject = st.text_input("Subject")
        desc = st.text_area("Detailed description", height=150)
        dept = st.selectbox("Department", list(depts))
        cat = st.selectbox("Category", ["Auto-suggest for me"] + ta.CATEGORIES)
        if st.form_submit_button("Submit"):
            if cat.startswith("Auto"):
                cat, _ = ta.suggest_category(subject + " " + desc)
            ok, res = cm.submit(user["id"], kind, subject, desc, cat, depts[dept])
            if ok:
                st.success(f"Submitted! Your reference number is {res} (category: {cat}).")
            else:
                show_errors(res)


def student_track(user):
    st.header("My Submissions")
    c1, c2 = st.columns(2)
    status = c1.selectbox("Status", ["All"] + cm.STATUSES)
    kw = c2.text_input("Search")
    df = cm.search(student_id=user["id"], status=status, keyword=kw)
    if df.empty:
        st.info("No submissions found.")
        return
    st.dataframe(df[["ref_no", "kind", "subject", "category", "department", "status", "created_at"]],
                 width='stretch', hide_index=True)
    show_detail(pick_complaint(df, "stu_pick"))


# ---------------------------------------------------------------- Staff pages
def staff_manage(user):
    st.header("Complaint Management")
    depts = dept_map()
    c1, c2, c3, c4 = st.columns(4)
    dept = c1.selectbox("Department", ["All"] + list(depts))
    cat = c2.selectbox("Category", ["All"] + ta.CATEGORIES)
    status = c3.selectbox("Status", ["All"] + cm.STATUSES)
    kw = c4.text_input("Keyword / reference")
    d1, d2 = st.columns(2)
    dfrom = d1.date_input("From date", value=None)
    dto = d2.date_input("To date", value=None)
    df = cm.search(department=dept, category=cat, status=status, date_from=dfrom, date_to=dto, keyword=kw)
    if df.empty:
        st.info("No matching records.")
        return
    old = an.overdue(df, 7)
    if not old.empty:
        st.warning(f"{len(old)} complaint(s) have been unresolved for more than 7 days.")
    st.dataframe(df[["ref_no", "student", "subject", "category", "department", "assigned_to", "status", "created_at"]],
                 width='stretch', hide_index=True)
    row = pick_complaint(df, "mgr_pick")
    show_detail(row)
    cid = int(row["id"])

    st.divider()
    a, b = st.columns(2)
    with a:
        st.markdown("**Assign / forward**")
        staff = {s["name"]: s["id"] for s in auth.staff_members()}
        nd = st.selectbox("Department", list(depts), key="a_d")
        ns = st.selectbox("Staff member", list(staff), key="a_s")
        if st.button("Assign"):
            cm.assign(cid, depts[nd], staff[ns], user["id"]); st.success("Assigned."); st.rerun()
        st.markdown("**Update status**")
        new = st.selectbox("New status", cm.STATUSES, index=cm.STATUSES.index(row["status"]), key="s_new")
        note = st.text_input("Note (optional)")
        if st.button("Save status"):
            cm.update_status(cid, new, user["id"], note); st.success("Status updated."); st.rerun()
    with b:
        st.markdown("**Respond to student**")
        msg = st.text_area("Response", key="resp")
        if st.button("Send response"):
            if cm.add_response(cid, user["id"], msg):
                st.success("Response saved."); st.rerun()
            else:
                st.error("Response cannot be empty.")
        st.markdown("**Category suggestion**")
        sug, hits = ta.suggest_category(row["subject"] + " " + row["description"])
        st.write(f"Suggested: **{sug}**  | keywords: {', '.join(hits) or 'none'}")
        fix = st.selectbox("Correct category", ta.CATEGORIES, index=ta.CATEGORIES.index(sug), key="fix")
        if st.button("Save category"):
            cm.set_category(cid, fix, user["id"]); st.success("Category saved."); st.rerun()


def staff_text_analysis(user):
    st.header("Text Analysis & Issue Identification")
    df = cm.search()
    if df.empty:
        st.info("No data yet.")
        return
    texts = (df["subject"] + " " + df["description"]).tolist()
    words = pd.Series(dict(ta.top_words(texts, 12)))
    c1, c2 = st.columns(2)
    c1.pyplot(an.bar_chart(words, "Most frequent words", ylabel="Count"))
    cats = an.count_by(df[~df.status.isin(cm.CLOSED)], "category")
    c2.pyplot(an.bar_chart(cats, "Open issues by category"))
    if not cats.empty:
        st.error(f"Most reported open issue: **{cats.index[0]}** ({cats.iloc[0]} complaints)")
    st.subheader("Similar complaints")
    thr = st.slider("Similarity threshold", 0.1, 0.9, 0.25, 0.05)
    groups = ta.group_similar(df, thr)
    if groups:
        st.dataframe(pd.DataFrame(groups), width='stretch', hide_index=True)
    else:
        st.caption("No groups.")
    st.subheader("Try the category suggester")
    t = st.text_area("Type a complaint")
    if t:
        cat, hits = ta.suggest_category(t)
        st.write(f"Suggested category: **{cat}** (keywords: {', '.join(hits) or 'none'})")


def dashboard(user):
    st.header("Analytical Dashboard")
    df = cm.search()
    if df.empty:
        st.info("No data yet.")
        return
    depts = ["All"] + sorted(df["department"].dropna().unique())
    c1, c2 = st.columns(2)
    dsel = c1.selectbox("Department", depts)
    period = c2.radio("Period", list(an.PERIOD_CODES), horizontal=True, index=2)
    if dsel != "All":
        df = df[df.department == dsel]
    if df.empty:
        st.info("No data for this selection.")
        return
    s = an.summary(df)
    cols = st.columns(6)
    for col, (label, key) in zip(cols, [("Total", "total"), ("Pending", "pending"), ("In progress", "in_progress"),
                                        ("Resolved", "resolved"), ("Unresolved", "unresolved"), ("Avg days to resolve", "avg_days")]):
        col.metric(label, s[key])
    r1, r2 = st.columns(2)
    r1.pyplot(an.pie_chart(an.count_by(df, "status"), "Complaints by status"))
    r2.pyplot(an.bar_chart(an.count_by(df, "category"), "Most reported problems"))
    r3, r4 = st.columns(2)
    r3.pyplot(an.bar_chart(an.count_by(df, "department"), "Complaints per department"))
    r4.pyplot(an.line_chart(an.trend(df, period), f"Complaints received ({period.lower()})"))
    st.subheader("Staff with most assigned complaints")
    st.dataframe(an.count_by(df, "assigned_to").rename("complaints"), width='stretch')
    st.download_button("Download report (CSV)", df.drop(columns=["description"]).to_csv(index=False),
                       "complaint_report.csv", "text/csv")


# ---------------------------------------------------------------- Admin pages
def admin_users(user):
    st.header("Manage Users & Departments")
    depts = dept_map()
    users = pd.DataFrame(auth.list_users())
    st.dataframe(users, width='stretch', hide_index=True)
    t1, t2, t3 = st.tabs(["Add user", "Edit / delete user", "Departments"])
    with t1:
        with st.form("add_user", clear_on_submit=True):
            lid = st.text_input("Login ID"); name = st.text_input("Name"); email = st.text_input("Email")
            pw = st.text_input("Password", type="password")
            role = st.selectbox("Role", ["Student", "Staff", "Administrator"])
            d = st.selectbox("Department (staff)", ["None"] + list(depts))
            if st.form_submit_button("Add"):
                ok, msgs = auth.add_user(lid, name, email, pw, role, depts.get(d))
                if ok:
                    st.success(msgs[0])
                else:
                    show_errors(msgs)
    with t2:
        if not users.empty:
            pick = st.selectbox("User", users["login_id"].tolist())
            u = users[users.login_id == pick].iloc[0]
            name = st.text_input("Name", u["name"], key="e_n")
            email = st.text_input("Email", u["email"] or "", key="e_e")
            roles = ["Student", "Staff", "Administrator"]
            role = st.selectbox("Role", roles, index=roles.index(u["role"]), key="e_r")
            dn = ["None"] + list(depts)
            d = st.selectbox("Department", dn, index=dn.index(u["department"]) if u["department"] in dn else 0, key="e_d")
            active = st.checkbox("Active", bool(u["is_active"]))
            npw = st.text_input("New password (leave blank to keep)", type="password")
            c1, c2 = st.columns(2)
            if c1.button("Update user"):
                auth.update_user(int(u["id"]), name, email, role, depts.get(d), active, npw)
                st.success("Updated."); st.rerun()
            if c2.button("Delete user"):
                if u["login_id"] == user["login_id"]:
                    st.error("You cannot delete yourself.")
                else:
                    auth.delete_user(int(u["id"])); st.success("Deleted."); st.rerun()
    with t3:
        from db import execute
        nd = st.text_input("New department name")
        if st.button("Add department") and nd.strip():
            try:
                execute("INSERT INTO departments (name) VALUES (%s)", (nd.strip(),)); st.rerun()
            except Exception:
                st.error("Department already exists.")


# ---------------------------------------------------------------- Router
def main():
    user = st.session_state.get("user")
    if not user:
        login_page()
        return
    role = user["role"]
    pages = {
        "Student": {"Submit": student_submit, "My Submissions": student_track},
        "Staff": {"Complaint Management": staff_manage, "Text Analysis": staff_text_analysis, "Dashboard": dashboard},
        "Administrator": {"Complaint Management": staff_manage, "Text Analysis": staff_text_analysis,
                          "Dashboard": dashboard, "Manage Users": admin_users},
    }[role]
    st.sidebar.title("🎓 Complaint System")
    st.sidebar.write(f"**{user['name']}**  \n{role}")
    choice = st.sidebar.radio("Go to", list(pages))
    if st.sidebar.button("Logout"):
        st.session_state.clear(); st.rerun()
    pages[choice](user)


main()
