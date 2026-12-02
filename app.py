import sqlite3
import streamlit as st

# --- DATABASE SETUP ---
conn = sqlite3.connect("student_records.db", check_same_thread=False)
cur = conn.cursor()

# Table 1: Basic Student Information (Strictly 5 attributes)
cur.execute("""
    CREATE TABLE IF NOT EXISTS students (
        roll_no INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        department TEXT NOT NULL,
        semester INTEGER NOT NULL,
        email TEXT NOT NULL
    )
""")

# Table 2: Student Marks
cur.execute("""
    CREATE TABLE IF NOT EXISTS marks (
        mark_id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_no INTEGER NOT NULL,
        subject TEXT NOT NULL,
        marks_obtained REAL NOT NULL,
        max_marks REAL NOT NULL,
        FOREIGN KEY (roll_no) REFERENCES students(roll_no)
    )
""")
conn.commit()


# --- HELPER FUNCTIONS ---
def get_grade(pct):
    if pct >= 90:
        return "A+"
    elif pct >= 80:
        return "A"
    elif pct >= 70:
        return "B"
    elif pct >= 60:
        return "C"
    elif pct >= 40:
        return "D"
    return "F"


# --- STREAMLIT UI ---
st.set_page_config(
    page_title="Student Academic Record Management",
    page_icon="🌿",
    layout="wide",
)

st.title(":green[🌿 Student Academic Record Management]")
st.markdown("Manage :green[**Student Profiles**] and :orange[**Academic Performance**] in one unified portal.")

# Top KPI Summary Cards
cur.execute("SELECT COUNT(*) FROM students")
total_students = cur.fetchone()[0]

cur.execute("SELECT COUNT(*), AVG((marks_obtained / max_marks) * 100), MAX((marks_obtained / max_marks) * 100) FROM marks")
marks_stats = cur.fetchone()
total_entries = marks_stats[0]
avg_score = round(marks_stats[1], 1) if marks_stats[1] is not None else 0.0
top_score = round(marks_stats[2], 1) if marks_stats[2] is not None else 0.0

with st.container(border=True):
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Students", total_students, delta="Active Roster")
    m2.metric("Marks Entries", total_entries, delta="Recorded")
    m3.metric("Class Average", f"{avg_score}%", delta="Overall")
    m4.metric("Highest Score", f"{top_score}%", delta="Top Peak")

st.divider()

# Sidebar Navigation
with st.sidebar:
    st.header(":green[Academic Portal]")
    menu = st.radio(
        "Select Module",
        [
            "📊 Academic Overview & Report",
            "🎓 Student Info (CRUD)",
            "📝 Student Marks (CRUD)",
        ],
    )
    st.divider()
    st.success("**Theme:** Emerald & Mint\n\n**Engine:** Python + Streamlit + SQLite3")


# ==========================================
# SECTION 1: COMBINED ACADEMIC OVERVIEW
# ==========================================
if menu == "📊 Academic Overview & Report":
    st.subheader(":green[Complete Academic Performance Report]")

    with st.container(border=True):
        f1, f2 = st.columns([2, 1])
        search_q = f1.text_input("🔍 Search by Student Name or Roll No", placeholder="Type name or roll number...")
        dept_filter = f2.selectbox("🏛️ Filter by Department", ["All", "CSE", "ECE", "ME", "CE", "IT"])

    cur.execute("""
        SELECT s.roll_no, s.name, s.department, s.semester, m.subject, m.marks_obtained, m.max_marks
        FROM students s
        LEFT JOIN marks m ON s.roll_no = m.roll_no
        ORDER BY s.roll_no
    """)
    combined = cur.fetchall()

    filtered_rows = []
    subject_totals = {}
    subject_counts = {}

    for r in combined:
        roll_str = str(r[0])
        name_str = r[1].lower()
        dept_str = r[2]

        matches_search = (search_q.strip().lower() in name_str) or (search_q.strip() in roll_str)
        matches_dept = (dept_filter == "All") or (dept_str == dept_filter)

        if matches_search and matches_dept:
            if r[5] is not None and r[6]:
                pct = round((r[5] / r[6]) * 100, 1)
                marks_display = f"{r[5]} / {r[6]}"
                pct_display = f"{pct}%"
                grade_display = get_grade(pct)

                subj = r[4]
                subject_totals[subj] = subject_totals.get(subj, 0.0) + pct
                subject_counts[subj] = subject_counts.get(subj, 0) + 1
            else:
                marks_display = "Pending"
                pct_display = "-"
                grade_display = "-"

            filtered_rows.append({
                "Roll No": r[0],
                "Name": r[1],
                "Department": r[2],
                "Semester": r[3],
                "Subject": r[4] if r[4] else "No Marks Added",
                "Marks": marks_display,
                "Percentage": pct_display,
                "Grade": grade_display,
            })

    if filtered_rows:
        st.dataframe(filtered_rows, use_container_width=True, hide_index=True)

        if subject_totals:
            st.subheader(":green[Subject-Wise Average Performance (%)]")
            chart_data = {
                subj: round(subject_totals[subj] / subject_counts[subj], 1)
                for subj in subject_totals
            }
            st.bar_chart(chart_data, color="#1B7A43")
    else:
        st.info("No matching records found. Add students or adjust your search filters.")


# ==========================================
# SECTION 2: TABLE 1 - BASIC STUDENT INFO
# ==========================================
elif menu == "🎓 Student Info (CRUD)":
    st.subheader(":green[Basic Student Information (5 Attributes)]")
    tab1, tab2, tab3, tab4 = st.tabs([
        "➕ Add Student",
        "📋 View Directory",
        "✏️ Update Student",
        "🗑️ Delete Student",
    ])

    # CREATE
    with tab1:
        with st.form("add_student_form", clear_on_submit=True):
            st.markdown("**:green[Enter New Student Details]**")
            c1, c2 = st.columns(2)
            roll_no = c1.number_input("Roll Number", min_value=1, step=1)
            name = c2.text_input("Full Name", placeholder="Enter student full name")

            c3, c4, c5 = st.columns(3)
            dept = c3.selectbox("Department", ["CSE", "ECE", "ME", "CE", "IT"])
            sem = c4.number_input("Semester", min_value=1, max_value=8, step=1)
            email = c5.text_input("Email Address", placeholder="student@chitkara.edu.in")

            submit_add = st.form_submit_button("Save Student Record", type="primary")

            if submit_add:
                if name.strip() and "@" in email:
                    try:
                        cur.execute(
                            "INSERT INTO students VALUES (?, ?, ?, ?, ?)",
                            (roll_no, name.strip(), dept, sem, email.strip()),
                        )
                        conn.commit()
                        st.success(f"Added {name.strip()} (Roll No: {roll_no}).")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error(f"Roll Number {roll_no} already exists.")
                else:
                    st.warning("Enter a valid name and email address.")

    # READ
    with tab2:
        cur.execute("SELECT * FROM students ORDER BY roll_no")
        rows = cur.fetchall()
        if rows:
            st.dataframe(
                [
                    {
                        "Roll No": r[0],
                        "Name": r[1],
                        "Department": r[2],
                        "Semester": r[3],
                        "Email": r[4],
                    }
                    for r in rows
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No student records found.")

    # UPDATE
    with tab3:
        cur.execute("SELECT roll_no, name FROM students ORDER BY roll_no")
        students_upd = cur.fetchall()

        if students_upd:
            selected_student = st.selectbox(
                "Select Student to Update",
                students_upd,
                format_func=lambda x: f"{x[0]} - {x[1]}",
            )
            cur.execute("SELECT * FROM students WHERE roll_no = ?", (selected_student[0],))
            student = cur.fetchone()

            with st.form("update_student_form"):
                c1, c2 = st.columns(2)
                new_name = c1.text_input("Full Name", value=student[1])
                depts = ["CSE", "ECE", "ME", "CE", "IT"]
                new_dept = c2.selectbox(
                    "Department",
                    depts,
                    index=depts.index(student[2]) if student[2] in depts else 0,
                )

                c3, c4 = st.columns(2)
                new_sem = c3.number_input("Semester", min_value=1, max_value=8, value=int(student[3]), step=1)
                new_email = c4.text_input("Email Address", value=student[4])

                submit_upd = st.form_submit_button("Update Student", type="primary")

                if submit_upd:
                    if new_name.strip() and "@" in new_email:
                        cur.execute(
                            "UPDATE students SET name=?, department=?, semester=?, email=? WHERE roll_no=?",
                            (new_name.strip(), new_dept, new_sem, new_email.strip(), selected_student[0]),
                        )
                        conn.commit()
                        st.success("Student record updated!")
                        st.rerun()
                    else:
                        st.warning("Enter a valid name and email.")
        else:
            st.info("No students available to update.")

    # DELETE
    with tab4:
        cur.execute("SELECT roll_no, name FROM students ORDER BY roll_no")
        students_del = cur.fetchall()

        if students_del:
            del_choice = st.selectbox(
                "Select Student to Delete",
                students_del,
                format_func=lambda x: f"{x[0]} - {x[1]}",
            )
            confirm_del = st.checkbox(f"Confirm deletion of {del_choice[1]} and all their associated marks")
            if st.button("Delete Student", type="primary", disabled=not confirm_del):
                cur.execute("DELETE FROM marks WHERE roll_no = ?", (del_choice[0],))
                cur.execute("DELETE FROM students WHERE roll_no = ?", (del_choice[0],))
                conn.commit()
                st.success(f"Deleted {del_choice[1]}.")
                st.rerun()
        else:
            st.info("No students available to delete.")


# ==========================================
# SECTION 3: TABLE 2 - STUDENT MARKS
# ==========================================
elif menu == "📝 Student Marks (CRUD)":
    st.subheader(":green[Student Marks Management]")
    tab1, tab2, tab3, tab4 = st.tabs([
        "➕ Add Marks",
        "📋 View Marks",
        "✏️ Update Marks",
        "🗑️ Delete Marks",
    ])

    # CREATE
    with tab1:
        cur.execute("SELECT roll_no, name FROM students ORDER BY roll_no")
        students_list = cur.fetchall()

        if students_list:
            with st.form("add_marks_form", clear_on_submit=True):
                st.markdown("**:green[Enter Subject Score]**")
                c1, c2 = st.columns(2)
                student_choice = c1.selectbox(
                    "Select Student",
                    students_list,
                    format_func=lambda x: f"{x[0]} - {x[1]}",
                )
                subject = c2.text_input("Subject Name", placeholder="e.g. Data Structures")

                c3, c4 = st.columns(2)
                marks_obt = c3.number_input("Marks Obtained", min_value=0.0, step=0.5)
                max_marks = c4.number_input("Maximum Marks", min_value=1.0, value=100.0, step=1.0)

                submit_mark = st.form_submit_button("Save Marks", type="primary")

                if submit_mark:
                    if subject.strip():
                        if marks_obt <= max_marks:
                            cur.execute(
                                "INSERT INTO marks (roll_no, subject, marks_obtained, max_marks) VALUES (?, ?, ?, ?)",
                                (student_choice[0], subject.strip(), marks_obt, max_marks),
                            )
                            conn.commit()
                            st.success(f"Saved {subject.strip()} marks for {student_choice[1]}.")
                            st.rerun()
                        else:
                            st.error("Marks obtained cannot exceed maximum marks.")
                    else:
                        st.warning("Please enter a subject name.")
        else:
            st.warning("Add a student first in 'Student Info (CRUD)' before entering marks.")

    # READ
    with tab2:
        cur.execute("""
            SELECT m.mark_id, m.roll_no, s.name, m.subject, m.marks_obtained, m.max_marks
            FROM marks m
            JOIN students s ON m.roll_no = s.roll_no
            ORDER BY m.roll_no
        """)
        mark_rows = cur.fetchall()
        if mark_rows:
            st.dataframe(
                [
                    {
                        "Mark ID": r[0],
                        "Roll No": r[1],
                        "Student Name": r[2],
                        "Subject": r[3],
                        "Obtained": r[4],
                        "Max Marks": r[5],
                        "Percentage": f"{round((r[4]/r[5])*100, 1)}%",
                    }
                    for r in mark_rows
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No marks records found.")

    # UPDATE
    with tab3:
        cur.execute("""
            SELECT m.mark_id, m.roll_no, s.name, m.subject, m.marks_obtained, m.max_marks
            FROM marks m
            JOIN students s ON m.roll_no = s.roll_no
        """)
        all_marks = cur.fetchall()

        if all_marks:
            selected_mark = st.selectbox(
                "Select Marks Record to Update",
                all_marks,
                format_func=lambda x: f"ID {x[0]} | {x[2]} ({x[1]}) - {x[3]}",
            )
            with st.form("update_marks_form"):
                upd_sub = st.text_input("Subject", value=selected_mark[3])
                c1, c2 = st.columns(2)
                upd_obt = c1.number_input("Marks Obtained", min_value=0.0, value=float(selected_mark[4]), step=0.5)
                upd_max = c2.number_input("Maximum Marks", min_value=1.0, value=float(selected_mark[5]), step=1.0)
                submit_upd_mark = st.form_submit_button("Update Marks", type="primary")

                if submit_upd_mark:
                    if upd_obt <= upd_max and upd_sub.strip():
                        cur.execute(
                            "UPDATE marks SET subject=?, marks_obtained=?, max_marks=? WHERE mark_id=?",
                            (upd_sub.strip(), upd_obt, upd_max, selected_mark[0]),
                        )
                        conn.commit()
                        st.success("Marks updated!")
                        st.rerun()
                    else:
                        st.error("Check subject name and ensure obtained marks do not exceed maximum marks.")
        else:
            st.info("No marks available to update.")

    # DELETE
    with tab4:
        cur.execute("""
            SELECT m.mark_id, m.roll_no, s.name, m.subject
            FROM marks m
            JOIN students s ON m.roll_no = s.roll_no
        """)
        del_marks = cur.fetchall()

        if del_marks:
            del_mark_choice = st.selectbox(
                "Select Marks Entry to Delete",
                del_marks,
                format_func=lambda x: f"ID {x[0]} | {x[2]} ({x[1]}) - {x[3]}",
            )
            if st.button("Delete Marks Entry", type="primary"):
                cur.execute("DELETE FROM marks WHERE mark_id = ?", (del_mark_choice[0],))
                conn.commit()
                st.success("Marks entry deleted.")
                st.rerun()
        else:
            st.info("No marks available to delete.")