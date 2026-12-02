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


# --- STREAMLIT UI ---
st.set_page_config(page_title="Student Academic Record Management", layout="wide")
st.title("Student Academic Record Management")

menu = st.sidebar.radio(
    "Select Section",
    ["1. Student Info (CRUD)", "2. Student Marks (CRUD)", "3. View Combined Records"]
)

# ==========================================
# SECTION 1: TABLE 1 - BASIC STUDENT INFO
# ==========================================
if menu == "1. Student Info (CRUD)":
    st.header("Basic Student Information")
    tab1, tab2, tab3, tab4 = st.tabs(["Add Student", "View Students", "Update Student", "Delete Student"])

    # CREATE
    with tab1:
        st.subheader("Add New Student")
        with st.form("add_student_form", clear_on_submit=True):
            roll_no = st.number_input("Roll Number", min_value=1, step=1)
            name = st.text_input("Full Name")
            dept = st.selectbox("Department", ["CSE", "ECE", "ME", "CE", "IT"])
            sem = st.number_input("Semester", min_value=1, max_value=8, step=1)
            email = st.text_input("Email")
            submit_add = st.form_submit_button("Save Student")

            if submit_add:
                if name.strip() and email.strip():
                    try:
                        cur.execute(
                            "INSERT INTO students VALUES (?, ?, ?, ?, ?)",
                            (roll_no, name.strip(), dept, sem, email.strip())
                        )
                        conn.commit()
                        st.success(f"Student {name} (Roll No: {roll_no}) added successfully!")
                    except sqlite3.IntegrityError:
                        st.error("Roll Number already exists!")
                else:
                    st.warning("Please fill in all fields.")

    # READ
    with tab2:
        st.subheader("All Registered Students")
        cur.execute("SELECT * FROM students")
        rows = cur.fetchall()
        if rows:
            st.table(
                [{"Roll No": r[0], "Name": r[1], "Department": r[2], "Semester": r[3], "Email": r[4]} for r in rows]
            )
        else:
            st.info("No student records found.")

    # UPDATE
    with tab3:
        st.subheader("Update Student Details")
        cur.execute("SELECT roll_no FROM students")
        roll_list = [r[0] for r in cur.fetchall()]

        if roll_list:
            selected_roll = st.selectbox("Select Roll Number to Update", roll_list)
            cur.execute("SELECT * FROM students WHERE roll_no = ?", (selected_roll,))
            student = cur.fetchone()

            with st.form("update_student_form"):
                new_name = st.text_input("Full Name", value=student[1])
                depts = ["CSE", "ECE", "ME", "CE", "IT"]
                new_dept = st.selectbox("Department", depts, index=depts.index(student[2]) if student[2] in depts else 0)
                new_sem = st.number_input("Semester", min_value=1, max_value=8, value=int(student[3]), step=1)
                new_email = st.text_input("Email", value=student[4])
                submit_upd = st.form_submit_button("Update Student")

                if submit_upd:
                    cur.execute(
                        "UPDATE students SET name=?, department=?, semester=?, email=? WHERE roll_no=?",
                        (new_name.strip(), new_dept, new_sem, new_email.strip(), selected_roll)
                    )
                    conn.commit()
                    st.success("Student record updated!")
        else:
            st.info("No students available to update.")

    # DELETE
    with tab4:
        st.subheader("Delete Student")
        cur.execute("SELECT roll_no, name FROM students")
        students_del = cur.fetchall()

        if students_del:
            del_choice = st.selectbox(
                "Select Student to Delete",
                students_del,
                format_func=lambda x: f"{x[0]} - {x[1]}"
            )
            if st.button("Delete Student Record"):
                cur.execute("DELETE FROM marks WHERE roll_no = ?", (del_choice[0],))
                cur.execute("DELETE FROM students WHERE roll_no = ?", (del_choice[0],))
                conn.commit()
                st.success(f"Deleted {del_choice[1]} and their marks.")
                st.rerun()
        else:
            st.info("No students available to delete.")


# ==========================================
# SECTION 2: TABLE 2 - STUDENT MARKS
# ==========================================
elif menu == "2. Student Marks (CRUD)":
    st.header("Student Marks Management")
    tab1, tab2, tab3, tab4 = st.tabs(["Add Marks", "View Marks", "Update Marks", "Delete Marks"])

    # CREATE
    with tab1:
        st.subheader("Add Subject Marks")
        cur.execute("SELECT roll_no, name FROM students")
        students_list = cur.fetchall()

        if students_list:
            with st.form("add_marks_form", clear_on_submit=True):
                student_choice = st.selectbox(
                    "Select Student",
                    students_list,
                    format_func=lambda x: f"{x[0]} - {x[1]}"
                )
                subject = st.text_input("Subject Name")
                marks_obt = st.number_input("Marks Obtained", min_value=0.0, step=0.5)
                max_marks = st.number_input("Maximum Marks", min_value=1.0, value=100.0, step=1.0)
                submit_mark = st.form_submit_button("Save Marks")

                if submit_mark:
                    if subject.strip():
                        if marks_obt <= max_marks:
                            cur.execute(
                                "INSERT INTO marks (roll_no, subject, marks_obtained, max_marks) VALUES (?, ?, ?, ?)",
                                (student_choice[0], subject.strip(), marks_obt, max_marks)
                            )
                            conn.commit()
                            st.success("Marks added successfully!")
                        else:
                            st.error("Marks obtained cannot exceed maximum marks.")
                    else:
                        st.warning("Enter a subject name.")
        else:
            st.warning("Add a student in Section 1 first before entering marks.")

    # READ
    with tab2:
        st.subheader("All Marks Records")
        cur.execute("""
            SELECT m.mark_id, m.roll_no, s.name, m.subject, m.marks_obtained, m.max_marks
            FROM marks m
            JOIN students s ON m.roll_no = s.roll_no
        """)
        mark_rows = cur.fetchall()
        if mark_rows:
            st.table([
                {
                    "Mark ID": r[0],
                    "Roll No": r[1],
                    "Student Name": r[2],
                    "Subject": r[3],
                    "Marks Obtained": r[4],
                    "Max Marks": r[5]
                }
                for r in mark_rows
            ])
        else:
            st.info("No marks records found.")

    # UPDATE
    with tab3:
        st.subheader("Update Marks")
        cur.execute("""
            SELECT m.mark_id, m.roll_no, s.name, m.subject, m.marks_obtained, m.max_marks
            FROM marks m
            JOIN students s ON m.roll_no = s.roll_no
        """)
        all_marks = cur.fetchall()

        if all_marks:
            selected_mark = st.selectbox(
                "Select Record to Update",
                all_marks,
                format_func=lambda x: f"ID {x[0]} | {x[2]} ({x[1]}) - {x[3]}"
            )
            with st.form("update_marks_form"):
                upd_sub = st.text_input("Subject", value=selected_mark[3])
                upd_obt = st.number_input("Marks Obtained", min_value=0.0, value=float(selected_mark[4]), step=0.5)
                upd_max = st.number_input("Maximum Marks", min_value=1.0, value=float(selected_mark[5]), step=1.0)
                submit_upd_mark = st.form_submit_button("Update Marks")

                if submit_upd_mark:
                    if upd_obt <= upd_max:
                        cur.execute(
                            "UPDATE marks SET subject=?, marks_obtained=?, max_marks=? WHERE mark_id=?",
                            (upd_sub.strip(), upd_obt, upd_max, selected_mark[0])
                        )
                        conn.commit()
                        st.success("Marks updated!")
                    else:
                        st.error("Marks obtained cannot exceed maximum marks.")
        else:
            st.info("No marks available to update.")

    # DELETE
    with tab4:
        st.subheader("Delete Marks Entry")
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
                format_func=lambda x: f"ID {x[0]} | {x[2]} ({x[1]}) - {x[3]}"
            )
            if st.button("Delete Marks"):
                cur.execute("DELETE FROM marks WHERE mark_id = ?", (del_mark_choice[0],))
                conn.commit()
                st.success("Marks entry deleted.")
                st.rerun()
        else:
            st.info("No marks available to delete.")


# ==========================================
# SECTION 3: COMBINED REPORT
# ==========================================
elif menu == "3. View Combined Records":
    st.header("Complete Student Academic Overview")
    cur.execute("""
        SELECT s.roll_no, s.name, s.department, s.semester, m.subject, m.marks_obtained, m.max_marks
        FROM students s
        LEFT JOIN marks m ON s.roll_no = m.roll_no
    """)
    combined = cur.fetchall()
    if combined:
        st.table([
            {
                "Roll No": r[0],
                "Name": r[1],
                "Department": r[2],
                "Semester": r[3],
                "Subject": r[4] if r[4] else "N/A",
                "Marks": f"{r[5]}/{r[6]}" if r[5] is not None else "N/A"
            }
            for r in combined
        ])
    else:
        st.info("No records available.")