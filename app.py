import os
import sqlite3
import json
import re
import statistics
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st


# ============================================================
# CLASSROOMOS V2 — CONFIGURATION
# ============================================================

APP_NAME = "ClassroomOS"
DB_FILE = "classroomos.db"

st.set_page_config(
    page_title="ClassroomOS | Teacher Dashboard",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# DESIGN
# ============================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background: #0b1020;
        color: #edf0fa;
    }

    [data-testid="stSidebar"] {
        background: #11182a;
        border-right: 1px solid #26314a;
    }

    [data-testid="stSidebar"] * {
        color: #e8ecf8;
    }

    [data-testid="stHeader"] {
        background: rgba(11, 16, 32, 0.9);
    }

    h1, h2, h3 {
        color: #f4f6ff !important;
        letter-spacing: -0.5px;
    }

    p, label, .stMarkdown {
        color: #d3d9eb;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #18223a, #141c30);
        border: 1px solid #2b3855;
        border-radius: 15px;
        padding: 18px 20px;
    }

    [data-testid="stMetricLabel"] {
        color: #aab6d1 !important;
    }

    [data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-weight: 800;
    }

    div[data-testid="stForm"] {
        background: #141d31;
        border: 1px solid #2b3855;
        border-radius: 14px;
        padding: 18px;
    }

    .hero {
        background: linear-gradient(115deg, #202c50, #30265a 60%, #1c3150);
        border: 1px solid #46527b;
        border-radius: 20px;
        padding: 25px 28px;
        margin-bottom: 22px;
    }

    .hero-title {
        font-size: 30px;
        font-weight: 800;
        color: white;
        margin-bottom: 5px;
    }

    .hero-subtitle {
        color: #c3cbea;
        font-size: 14px;
    }

    .section-label {
        color: #9daed2;
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1.3px;
        margin-bottom: 7px;
    }

    .info-card {
        background: #151f34;
        border: 1px solid #293754;
        border-radius: 15px;
        padding: 18px;
        min-height: 100px;
    }

    .info-card-title {
        color: #a9b8d7;
        font-size: 13px;
        margin-bottom: 8px;
    }

    .info-card-value {
        color: white;
        font-size: 25px;
        font-weight: 800;
    }

    .muted {
        color: #91a0bf;
        font-size: 13px;
    }

    .student-pill {
        background: #202c49;
        color: #dfe7ff;
        border: 1px solid #35466b;
        border-radius: 20px;
        padding: 5px 10px;
        font-size: 12px;
    }

    .stButton > button {
        border-radius: 10px;
        border: 1px solid #5265a0;
        background: linear-gradient(135deg, #596fe2, #7656d9);
        color: white;
        font-weight: 700;
        min-height: 40px;
    }

    .stButton > button:hover {
        border-color: #9daaff;
        color: white;
        background: linear-gradient(135deg, #687ff0, #8867eb);
    }

    .stDownloadButton > button {
        border-radius: 10px;
    }

    input, textarea {
        color: #f4f6ff !important;
    }

    [data-baseweb="select"] > div {
        background: #17223a;
        border-color: #354363;
    }

    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border: 1px solid #2b3855;
        border-radius: 12px;
        overflow: hidden;
    }

    [data-testid="stChatMessage"] {
        background: #151f34;
        border: 1px solid #293754;
        border-radius: 14px;
    }

    hr {
        border-color: #293754;
    }

    #MainMenu, footer {
        visibility: hidden;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DATABASE
# ============================================================

def get_connection():
    connection = sqlite3.connect(DB_FILE, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_database():
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                class_name TEXT NOT NULL DEFAULT '8A',
                email TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS grades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                grade REAL NOT NULL CHECK(grade >= 2 AND grade <= 6),
                assessment_type TEXT DEFAULT 'Текуща оценка',
                assessment_name TEXT DEFAULT '',
                grade_date TEXT NOT NULL,
                comment TEXT DEFAULT '',
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS homework (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                subject TEXT NOT NULL,
                description TEXT DEFAULT '',
                assigned_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                class_name TEXT DEFAULT '',
                max_score REAL DEFAULT 100
            );

            CREATE TABLE IF NOT EXISTS homework_submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                homework_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Не е предадено',
                score REAL,
                feedback TEXT DEFAULT '',
                submitted_at TEXT DEFAULT '',
                UNIQUE(homework_id, student_id),
                FOREIGN KEY(homework_id) REFERENCES homework(id) ON DELETE CASCADE,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL,
                note TEXT DEFAULT '',
                UNIQUE(student_id, attendance_date),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """
        )


def query_df(sql, params=()):
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def execute(sql, params=()):
    with get_connection() as conn:
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor.lastrowid


def get_students(class_name=None):
    if class_name and class_name != "Всички класове":
        return query_df(
            """
            SELECT * FROM students
            WHERE class_name = ?
            ORDER BY last_name, first_name
            """,
            (class_name,),
        )
    return query_df(
        "SELECT * FROM students ORDER BY class_name, last_name, first_name"
    )


def student_full_name(student):
    return f"{student['first_name']} {student['last_name']}"


def get_student_averages(class_name=None):
    sql = """
        SELECT s.id, s.first_name, s.last_name, s.class_name,
               AVG(g.grade) AS average,
               COUNT(g.id) AS grade_count
        FROM students s
        LEFT JOIN grades g ON s.id = g.student_id
    """
    params = ()

    if class_name and class_name != "Всички класове":
        sql += " WHERE s.class_name = ?"
        params = (class_name,)

    sql += """
        GROUP BY s.id
        ORDER BY average DESC, s.last_name, s.first_name
    """
    return query_df(sql, params)


def get_classes():
    df = query_df(
        "SELECT DISTINCT class_name FROM students ORDER BY class_name"
    )
    return df["class_name"].tolist() if not df.empty else []


def get_subjects():
    df = query_df(
        "SELECT DISTINCT subject FROM grades UNION SELECT DISTINCT subject FROM homework ORDER BY subject"
    )
    return df["subject"].dropna().tolist() if not df.empty else []


def ensure_homework_submissions(homework_id, class_name):
    students = get_students(class_name)
    for _, student in students.iterrows():
        execute(
            """
            INSERT OR IGNORE INTO homework_submissions
            (homework_id, student_id, status)
            VALUES (?, ?, 'Не е предадено')
            """,
            (int(homework_id), int(student["id"])),
        )


# ============================================================
# OPTIONAL DEMO DATA
# ============================================================

def add_demo_data():
    if not get_students().empty:
        return

    demo_students = [
        ("Иван", "Петров", "8А"),
        ("Мария", "Иванова", "8А"),
        ("Георги", "Димитров", "8А"),
        ("Елена", "Георгиева", "8А"),
        ("Николай", "Стоянов", "8А"),
        ("Виктория", "Тодорова", "8А"),
        ("Александър", "Николов", "8Б"),
        ("Анна", "Павлова", "8Б"),
    ]

    ids = []
    for first, last, class_name in demo_students:
        ids.append(
            execute(
                """
                INSERT INTO students
                (first_name, last_name, class_name, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (first, last, class_name, date.today().isoformat()),
            )
        )

    subjects = ["Математика", "Български език", "История", "Английски език"]
    sample_grades = [
        [6, 6, 5, 6], [6, 5, 6, 6], [5, 5, 4, 5],
        [4, 5, 5, 4], [3, 4, 4, 5], [5, 6, 5, 6],
        [5, 5, 6, 5], [6, 6, 6, 5],
    ]

    for index, student_id in enumerate(ids):
        for subject_index, subject in enumerate(subjects):
            for attempt in range(2):
                grade = sample_grades[index][subject_index]
                if attempt == 1 and grade > 2:
                    grade = max(2, grade - (index % 2))
                execute(
                    """
                    INSERT INTO grades
                    (student_id, subject, grade, assessment_type,
                     assessment_name, grade_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student_id,
                        subject,
                        grade,
                        "Текуща оценка",
                        "Начална примерна оценка",
                        (date.today() - timedelta(days=attempt * 5)).isoformat(),
                    ),
                )


init_database()


# ============================================================
# GENERAL HELPERS
# ============================================================

def page_header(title, subtitle=""):
    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-title">{title}</div>
            <div class="hero-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_row(items):
    columns = st.columns(len(items))
    for column, (label, value, delta) in zip(columns, items):
        column.metric(label, value, delta)


def student_options(class_name=None):
    students = get_students(class_name)
    return {
        f"{row['first_name']} {row['last_name']} — {row['class_name']} (ID {row['id']})": int(row["id"])
        for _, row in students.iterrows()
    }


def format_average(value):
    if pd.isna(value):
        return "—"
    return f"{float(value):.2f}"


def grade_color(value):
    if value >= 5.50:
        return "🟢"
    if value >= 4.50:
        return "🔵"
    if value >= 3.50:
        return "🟡"
    return "🔴"


# ============================================================
# DASHBOARD
# ============================================================

def show_dashboard():
    page_header(
        "Добре дошли в ClassroomOS",
        "Вашият център за управление на класа, оценките и учебния процес.",
    )

    students = get_students()
    grades = query_df(
        """
        SELECT g.*, s.first_name, s.last_name, s.class_name
        FROM grades g JOIN students s ON s.id = g.student_id
        """
    )
    homework = query_df("SELECT * FROM homework")
    attendance = query_df("SELECT * FROM attendance")

    average = grades["grade"].mean() if not grades.empty else 0
    best = get_student_averages()
    best_student = "Няма оценки"
    if not best.empty and pd.notna(best.iloc[0]["average"]):
        best_student = (
            f"{best.iloc[0]['first_name']} {best.iloc[0]['last_name']}"
        )

    metric_row(
        [
            ("Ученици", len(students), None),
            ("Въведени оценки", len(grades), None),
            ("Среден успех", f"{average:.2f}" if len(grades) else "—", None),
            ("Домашни работи", len(homework), None),
        ]
    )

    st.write("")
    left, right = st.columns([1.25, 1])

    with left:
        st.subheader("📊 Разпределение на оценките")
        if not grades.empty:
            distribution = (
                grades["grade"]
                .value_counts()
                .sort_index()
                .rename_axis("Оценка")
                .reset_index(name="Брой")
            )
            fig = px.bar(
                distribution,
                x="Оценка",
                y="Брой",
                text="Брой",
                color="Оценка",
                color_continuous_scale="Purples",
            )
            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=10, r=10, t=15, b=10),
                coloraxis_showscale=False,
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Все още няма въведени оценки.")

    with right:
        st.subheader("🏆 Най-добър среден успех")
        if not best.empty and pd.notna(best.iloc[0]["average"]):
            st.markdown(
                f"""
                <div class="info-card">
                    <div class="info-card-title">Лидер в класацията</div>
                    <div class="info-card-value">🏆 {best_student}</div>
                    <div class="muted">Среден успех: {best.iloc[0]['average']:.2f}</div>
                    <div class="muted">Оценки: {int(best.iloc[0]['grade_count'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.info("Добавете оценки, за да се появи класация.")

        st.write("")
        st.subheader("📅 Днешна посещаемост")
        today = date.today().isoformat()
        today_attendance = attendance[
            attendance["attendance_date"] == today
        ] if not attendance.empty else pd.DataFrame()

        present = (
            int((today_attendance["status"] == "Присъства").sum())
            if not today_attendance.empty else 0
        )
        absent = (
            int((today_attendance["status"] == "Отсъства").sum())
            if not today_attendance.empty else 0
        )
        st.metric("Присъстващи днес", present)
        st.metric("Отсъстващи днес", absent)

    st.write("")
    st.subheader("⭐ Топ 5 ученици")
    if not best.empty:
        top = best[best["average"].notna()].head(5).copy()
        if not top.empty:
            top["Ученик"] = top["first_name"] + " " + top["last_name"]
            top["Среден успех"] = top["average"].round(2)
            top = top[["Ученик", "class_name", "Среден успех", "grade_count"]]
            top.columns = ["Ученик", "Клас", "Среден успех", "Брой оценки"]
            st.dataframe(top, use_container_width=True, hide_index=True)
        else:
            st.info("Няма достатъчно данни за класация.")
    else:
        st.info("Добавете ученици и оценки, за да видите класацията.")


# ============================================================
# STUDENT MANAGEMENT
# ============================================================

def show_students():
    page_header(
        "Ученици",
        "Добавяйте, редактирайте и преглеждайте профилите на учениците.",
    )

    tab_list, tab_add, tab_edit, tab_import = st.tabs(
        ["📋 Списък", "➕ Нов ученик", "✏️ Редактиране / изтриване", "📥 Импорт"]
    )

    with tab_list:
        students = get_students()
        search = st.text_input("🔎 Търсене по име или клас", key="student_search")
        if search:
            mask = (
                students["first_name"].str.contains(search, case=False, na=False)
                | students["last_name"].str.contains(search, case=False, na=False)
                | students["class_name"].str.contains(search, case=False, na=False)
            )
            students = students[mask]

        if not students.empty:
            display = students[
                ["id", "first_name", "last_name", "class_name", "email", "notes"]
            ].copy()
            display.columns = [
                "ID", "Име", "Фамилия", "Клас", "Имейл", "Бележки"
            ]
            st.dataframe(display, use_container_width=True, hide_index=True)
            st.caption(f"Показани ученици: {len(students)}")
        else:
            st.info("Няма намерени ученици.")

    with tab_add:
        with st.form("add_student_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            first = c1.text_input("Име *")
            last = c2.text_input("Фамилия *")
            c3, c4 = st.columns(2)
            class_name = c3.text_input("Клас", value="8А")
            email = c4.text_input("Имейл")
            notes = st.text_area("Бележки за ученика")
            submitted = st.form_submit_button("Добави ученик", use_container_width=True)

        if submitted:
            if not first.strip() or not last.strip() or not class_name.strip():
                st.error("Името, фамилията и класът са задължителни.")
            else:
                execute(
                    """
                    INSERT INTO students
                    (first_name, last_name, class_name, email, notes, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        first.strip(),
                        last.strip(),
                        class_name.strip(),
                        email.strip(),
                        notes.strip(),
                        date.today().isoformat(),
                    ),
                )
                st.success("Ученикът е добавен успешно.")
                st.rerun()

    with tab_edit:
        students = get_students()
        if students.empty:
            st.info("Все още няма ученици.")
        else:
            options = student_options()
            selected_label = st.selectbox("Избери ученик", list(options.keys()))
            selected_id = options[selected_label]
            student = students[students["id"] == selected_id].iloc[0]

            with st.form("edit_student_form"):
                c1, c2 = st.columns(2)
                first = c1.text_input("Име", value=student["first_name"])
                last = c2.text_input("Фамилия", value=student["last_name"])
                c3, c4 = st.columns(2)
                class_name = c3.text_input("Клас", value=student["class_name"])
                email = c4.text_input("Имейл", value=student["email"] or "")
                notes = st.text_area("Бележки", value=student["notes"] or "")
                save = st.form_submit_button("Запази промените", use_container_width=True)

            if save:
                if not first.strip() or not last.strip() or not class_name.strip():
                    st.error("Името, фамилията и класът са задължителни.")
                else:
                    execute(
                        """
                        UPDATE students
                        SET first_name=?, last_name=?, class_name=?, email=?, notes=?
                        WHERE id=?
                        """,
                        (
                            first.strip(), last.strip(), class_name.strip(),
                            email.strip(), notes.strip(), selected_id,
                        ),
                    )
                    st.success("Профилът е обновен.")
                    st.rerun()

            st.divider()
            st.warning(
                "Изтриването на ученик изтрива и свързаните с него оценки, "
                "отсъствия и записи за домашни работи."
            )
            confirm = st.checkbox(
                "Потвърждавам, че искам да изтрия този ученик.",
                key=f"confirm_delete_student_{selected_id}",
            )
            if st.button(
                "🗑️ Изтрий ученика",
                disabled=not confirm,
                key=f"delete_student_{selected_id}",
            ):
                execute("DELETE FROM students WHERE id=?", (selected_id,))
                st.success("Ученикът и свързаните записи са изтрити.")
                st.rerun()

    with tab_import:
        st.write("Импортирайте ученици от CSV файл.")
        st.caption(
            "Файлът трябва да съдържа колони: first_name, last_name, class_name. "
            "Допълнителните колони email и notes са незадължителни."
        )
        uploaded = st.file_uploader("Избери CSV файл", type=["csv"])
        if uploaded:
            try:
                import_df = pd.read_csv(uploaded)
                st.dataframe(import_df.head(10), use_container_width=True)
                required = {"first_name", "last_name", "class_name"}
                if not required.issubset(set(import_df.columns)):
                    st.error("Липсват задължителни колони.")
                elif st.button("Импортирай учениците"):
                    count = 0
                    for _, row in import_df.iterrows():
                        if pd.isna(row["first_name"]) or pd.isna(row["last_name"]):
                            continue
                        execute(
                            """
                            INSERT INTO students
                            (first_name, last_name, class_name, email, notes, created_at)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                str(row["first_name"]).strip(),
                                str(row["last_name"]).strip(),
                                str(row["class_name"]).strip(),
                                str(row.get("email", "") or ""),
                                str(row.get("notes", "") or ""),
                                date.today().isoformat(),
                            ),
                        )
                        count += 1
                    st.success(f"Импортирани ученици: {count}")
                    st.rerun()
            except Exception as error:
                st.error(f"Грешка при прочитане на CSV: {error}")


# ============================================================
# GRADEBOOK
# ============================================================

def show_gradebook():
    page_header(
        "Електронен дневник",
        "Въвеждайте оценки за отделни ученици или за цял клас наведнъж.",
    )

    tab_single, tab_bulk, tab_history, tab_averages = st.tabs(
        ["➕ Нова оценка", "📝 Масово въвеждане", "📚 История и редакция", "📊 Среден успех"]
    )

    subjects_default = [
        "Математика", "Български език", "Английски език",
        "История", "География", "Биология", "Физика",
        "Химия", "Информатика", "Физическо възпитание",
    ]

    with tab_single:
        options = student_options()
        if not options:
            st.info("Първо добавете ученици.")
        else:
            with st.form("single_grade_form", clear_on_submit=True):
                selected_label = st.selectbox("Ученик", list(options.keys()))
                subject = st.selectbox("Предмет", sorted(set(subjects_default + get_subjects())))
                c1, c2 = st.columns(2)
                grade = c1.selectbox("Оценка", [2, 3, 4, 5, 6], index=3)
                assessment_type = c2.selectbox(
                    "Вид оценяване",
                    ["Текуща оценка", "Контролно", "Изпитване", "Домашна работа", "Проект", "Тест"],
                )
                assessment_name = st.text_input("Тема / описание")
                grade_date = st.date_input("Дата", value=date.today())
                comment = st.text_area("Коментар")
                save_grade = st.form_submit_button("💾 Запази оценката", use_container_width=True)

            if save_grade:
                execute(
                    """
                    INSERT INTO grades
                    (student_id, subject, grade, assessment_type,
                     assessment_name, grade_date, comment)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        options[selected_label], subject, float(grade),
                        assessment_type, assessment_name.strip(),
                        grade_date.isoformat(), comment.strip(),
                    ),
                )
                st.success("Оценката е записана.")
                st.rerun()

    with tab_bulk:
        st.write("Избери клас и предмет. Въведи оценки само за учениците, които оценяваш.")
        classes = get_classes()
        if not classes:
            st.info("Първо добавете ученици.")
        else:
            selected_class = st.selectbox("Клас", classes, key="bulk_class")
            subject = st.selectbox(
                "Предмет",
                sorted(set(subjects_default + get_subjects())),
                key="bulk_subject",
            )
            assessment_type = st.selectbox(
                "Вид оценяване",
                ["Текуща оценка", "Контролно", "Изпитване", "Домашна работа", "Проект", "Тест"],
                key="bulk_type",
            )
            assessment_name = st.text_input("Тема / описание", key="bulk_name")
            grade_date = st.date_input("Дата на оценяването", value=date.today(), key="bulk_date")

            class_students = get_students(selected_class)
            bulk_df = pd.DataFrame(
                {
                    "student_id": class_students["id"].astype(int),
                    "Ученик": class_students["first_name"] + " " + class_students["last_name"],
                    "Оценка": [None] * len(class_students),
                    "Коментар": [""] * len(class_students),
                }
            )

            edited = st.data_editor(
                bulk_df,
                use_container_width=True,
                hide_index=True,
                disabled=["student_id", "Ученик"],
                column_config={
                    "student_id": None,
                    "Оценка": st.column_config.SelectboxColumn(
                        "Оценка",
                        options=[None, 2, 3, 4, 5, 6],
                        help="Остави празно, ако ученикът няма оценка.",
                    ),
                    "Коментар": st.column_config.TextColumn("Коментар"),
                },
                key="bulk_grade_editor",
            )

            if st.button("💾 Запази всички въведени оценки", use_container_width=True):
                saved = 0
                for _, row in edited.iterrows():
                    value = row["Оценка"]
                    if pd.isna(value) or value is None:
                        continue
                    if float(value) < 2 or float(value) > 6:
                        continue
                    execute(
                        """
                        INSERT INTO grades
                        (student_id, subject, grade, assessment_type,
                         assessment_name, grade_date, comment)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            int(row["student_id"]),
                            subject,
                            float(value),
                            assessment_type,
                            assessment_name.strip(),
                            grade_date.isoformat(),
                            str(row["Коментар"] or ""),
                        ),
                    )
                    saved += 1

                if saved:
                    st.success(f"Успешно записени оценки: {saved}")
                    st.rerun()
                else:
                    st.warning("Не въведе нито една оценка.")

    with tab_history:
        grades = query_df(
            """
            SELECT g.id, s.first_name, s.last_name, s.class_name,
                   g.subject, g.grade, g.assessment_type,
                   g.assessment_name, g.grade_date, g.comment
            FROM grades g
            JOIN students s ON s.id = g.student_id
            ORDER BY g.grade_date DESC, g.id DESC
            """
        )

        if grades.empty:
            st.info("Все още няма оценки.")
        else:
            filter_class = st.selectbox(
                "Филтър по клас",
                ["Всички класове"] + get_classes(),
                key="grade_filter_class",
            )
            filter_subject = st.selectbox(
                "Филтър по предмет",
                ["Всички предмети"] + get_subjects(),
                key="grade_filter_subject",
            )
            filtered = grades.copy()
            if filter_class != "Всички класове":
                filtered = filtered[filtered["class_name"] == filter_class]
            if filter_subject != "Всички предмети":
                filtered = filtered[filtered["subject"] == filter_subject]

            display = filtered.copy()
            display["Ученик"] = display["first_name"] + " " + display["last_name"]
            display = display[
                ["id", "Ученик", "class_name", "subject", "grade",
                 "assessment_type", "assessment_name", "grade_date", "comment"]
            ]
            display.columns = [
                "ID", "Ученик", "Клас", "Предмет", "Оценка",
                "Вид", "Тема", "Дата", "Коментар"
            ]
            st.dataframe(display, use_container_width=True, hide_index=True)

            grade_ids = filtered["id"].astype(int).tolist()
            if grade_ids:
                selected_grade_id = st.selectbox(
                    "Избери оценка за редакция или изтриване",
                    grade_ids,
                    format_func=lambda value: (
                        f"#{value} — "
                        + str(
                            filtered.loc[filtered["id"] == value, "first_name"].iloc[0]
                        )
                        + " "
                        + str(
                            filtered.loc[filtered["id"] == value, "last_name"].iloc[0]
                        )
                        + " — "
                        + str(
                            filtered.loc[filtered["id"] == value, "subject"].iloc[0]
                        )
                        + " — "
                        + str(
                            filtered.loc[filtered["id"] == value, "grade"].iloc[0]
                        )
                    ),
                )
                selected = grades[grades["id"] == selected_grade_id].iloc[0]

                with st.form("edit_grade_form"):
                    c1, c2 = st.columns(2)
                    edit_grade = c1.selectbox(
                        "Оценка",
                        [2, 3, 4, 5, 6],
                        index=[2, 3, 4, 5, 6].index(int(selected["grade"])),
                    )
                    edit_subject = c2.text_input("Предмет", value=selected["subject"])
                    edit_type = st.text_input(
                        "Вид оценяване", value=selected["assessment_type"]
                    )
                    edit_name = st.text_input(
                        "Тема", value=selected["assessment_name"] or ""
                    )
                    edit_date = st.date_input(
                        "Дата",
                        value=date.fromisoformat(selected["grade_date"]),
                    )
                    edit_comment = st.text_area(
                        "Коментар", value=selected["comment"] or ""
                    )
                    update_grade = st.form_submit_button("Запази редакцията")

                if update_grade:
                    if not edit_subject.strip():
                        st.error("Предметът е задължителен.")
                    else:
                        execute(
                            """
                            UPDATE grades
                            SET grade=?, subject=?, assessment_type=?,
                                assessment_name=?, grade_date=?, comment=?
                            WHERE id=?
                            """,
                            (
                                float(edit_grade), edit_subject.strip(),
                                edit_type.strip(), edit_name.strip(),
                                edit_date.isoformat(), edit_comment.strip(),
                                selected_grade_id,
                            ),
                        )
                        st.success("Оценката е редактирана.")
                        st.rerun()

                confirm_delete = st.checkbox(
                    "Потвърждавам изтриването на избраната оценка.",
                    key=f"confirm_grade_{selected_grade_id}",
                )
                if st.button(
                    "🗑️ Изтрий оценката",
                    disabled=not confirm_delete,
                    key=f"delete_grade_{selected_grade_id}",
                ):
                    execute("DELETE FROM grades WHERE id=?", (selected_grade_id,))
                    st.success("Оценката е изтрита.")
                    st.rerun()

    with tab_averages:
        averages = get_student_averages()
        if averages.empty:
            st.info("Няма ученици.")
        else:
            only_graded = averages[averages["average"].notna()].copy()
            if only_graded.empty:
                st.info("Все още няма оценки.")
            else:
                only_graded["Ученик"] = (
                    only_graded["first_name"] + " " + only_graded["last_name"]
                )
                only_graded["Среден успех"] = only_graded["average"].round(2)
                display = only_graded[
                    ["Ученик", "class_name", "Среден успех", "grade_count"]
                ]
                display.columns = ["Ученик", "Клас", "Среден успех", "Брой оценки"]
                st.dataframe(display, use_container_width=True, hide_index=True)

                st.metric(
                    "Среден успех на всички въведени оценки",
                    f"{query_df('SELECT AVG(grade) AS avg FROM grades').iloc[0]['avg']:.2f}",
                )


# ============================================================
# HOMEWORK
# ============================================================

def show_homework():
    page_header(
        "Домашни работи",
        "Създавайте задачи, следете срокове и проверявайте предаването.",
    )

    tab_create, tab_list, tab_tracking = st.tabs(
        ["➕ Нова задача", "📋 Всички задачи", "📝 Предаване и проверка"]
    )

    with tab_create:
        classes = get_classes()
        if not classes:
            st.info("Добавете ученици, преди да създадете задача.")
        else:
            with st.form("homework_form", clear_on_submit=True):
                title = st.text_input("Заглавие на задачата *")
                subject = st.selectbox(
                    "Предмет",
                    sorted(set(
                        ["Математика", "Български език", "Английски език",
                         "История", "География", "Биология", "Информатика"]
                        + get_subjects()
                    )),
                )
                description = st.text_area("Описание и инструкции")
                class_name = st.selectbox("За кой клас?", classes)
                c1, c2 = st.columns(2)
                assigned = c1.date_input("Дата на задаване", value=date.today())
                due = c2.date_input("Краен срок", value=date.today() + timedelta(days=7))
                max_score = st.number_input("Максимален брой точки", min_value=1.0, value=100.0)
                create = st.form_submit_button("Създай домашна работа", use_container_width=True)

            if create:
                if not title.strip():
                    st.error("Въведи заглавие.")
                elif due < assigned:
                    st.error("Крайният срок не може да е преди датата на задаване.")
                else:
                    homework_id = execute(
                        """
                        INSERT INTO homework
                        (title, subject, description, assigned_date, due_date, class_name, max_score)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            title.strip(), subject, description.strip(),
                            assigned.isoformat(), due.isoformat(),
                            class_name, float(max_score),
                        ),
                    )
                    ensure_homework_submissions(homework_id, class_name)
                    st.success("Домашната работа е създадена.")
                    st.rerun()

    with tab_list:
        homework = query_df("SELECT * FROM homework ORDER BY due_date DESC")
        if homework.empty:
            st.info("Все още няма домашни работи.")
        else:
            for _, item in homework.iterrows():
                overdue = (
                    item["due_date"] < date.today().isoformat()
                )
                with st.expander(
                    f"{'🔴 Просрочена' if overdue else '📘'} {item['title']} — "
                    f"{item['subject']} — {item['class_name']}"
                ):
                    st.write(item["description"] or "Няма допълнително описание.")
                    st.write(f"**Зададена:** {item['assigned_date']}")
                    st.write(f"**Краен срок:** {item['due_date']}")
                    st.write(f"**Максимум точки:** {item['max_score']}")

                    submissions = query_df(
                        """
                        SELECT status, COUNT(*) AS count
                        FROM homework_submissions
                        WHERE homework_id=?
                        GROUP BY status
                        """,
                        (int(item["id"]),),
                    )
                    if not submissions.empty:
                        st.dataframe(submissions, hide_index=True, use_container_width=True)

                    confirm = st.checkbox(
                        "Потвърждавам изтриването на задачата.",
                        key=f"confirm_hw_{item['id']}",
                    )
                    if st.button(
                        "Изтрий задачата",
                        key=f"delete_hw_{item['id']}",
                        disabled=not confirm,
                    ):
                        execute("DELETE FROM homework WHERE id=?", (int(item["id"]),))
                        st.success("Задачата е изтрита.")
                        st.rerun()

    with tab_tracking:
        homework = query_df("SELECT * FROM homework ORDER BY due_date DESC")
        if homework.empty:
            st.info("Създайте домашна работа, за да проследявате предаването.")
        else:
            homework_map = {
                f"{row['title']} — {row['class_name']} — срок {row['due_date']}": int(row["id"])
                for _, row in homework.iterrows()
            }
            selected_label = st.selectbox("Избери задача", list(homework_map.keys()))
            homework_id = homework_map[selected_label]
            item = homework[homework["id"] == homework_id].iloc[0]

            ensure_homework_submissions(homework_id, item["class_name"])

            submissions = query_df(
                """
                SELECT hs.id, hs.student_id, s.first_name, s.last_name,
                       hs.status, hs.score, hs.feedback, hs.submitted_at
                FROM homework_submissions hs
                JOIN students s ON s.id = hs.student_id
                WHERE hs.homework_id=?
                ORDER BY s.last_name, s.first_name
                """,
                (homework_id,),
            )

            if not submissions.empty:
                edited = submissions.copy()
                edited["Ученик"] = edited["first_name"] + " " + edited["last_name"]
                edited = edited[
                    ["id", "student_id", "Ученик", "status", "score", "feedback"]
                ]

                edited_result = st.data_editor(
                    edited,
                    hide_index=True,
                    use_container_width=True,
                    disabled=["id", "student_id", "Ученик"],
                    column_config={
                        "id": None,
                        "student_id": None,
                        "status": st.column_config.SelectboxColumn(
                            "Статус",
                            options=[
                                "Не е предадено",
                                "Предадено",
                                "Проверено",
                                "Закъсняло",
                            ],
                        ),
                        "score": st.column_config.NumberColumn(
                            "Точки",
                            min_value=0,
                            max_value=float(item["max_score"]),
                            step=1,
                        ),
                        "feedback": st.column_config.TextColumn("Обратна връзка"),
                    },
                    key=f"homework_editor_{homework_id}",
                )

                if st.button("Запази промените по предаването"):
                    for _, row in edited_result.iterrows():
                        status = str(row["status"])
                        score = row["score"]
                        if pd.isna(score):
                            score = None
                        elif float(score) < 0 or float(score) > float(item["max_score"]):
                            st.error("Невалиден брой точки.")
                            st.stop()

                        execute(
                            """
                            UPDATE homework_submissions
                            SET status=?, score=?, feedback=?,
                                submitted_at=CASE
                                    WHEN ? IN ('Предадено','Проверено','Закъсняло')
                                    THEN ?
                                    ELSE submitted_at
                                END
                            WHERE id=?
                            """,
                            (
                                status, score, str(row["feedback"] or ""),
                                status, datetime.now().isoformat(timespec="minutes"),
                                int(row["id"]),
                            ),
                        )
                    st.success("Предаванията са обновени.")
                    st.rerun()

                total = len(submissions)
                submitted = int(
                    submissions["status"].isin(
                        ["Предадено", "Проверено", "Закъсняло"]
                    ).sum()
                )
                st.progress(submitted / total if total else 0)
                st.caption(f"Предадени: {submitted} от {total} ученици.")


# ============================================================
# ATTENDANCE
# ============================================================

def show_attendance():
    page_header(
        "Присъствия",
        "Водете дневник на присъствията и следете отсъствията на учениците.",
    )

    tab_register, tab_history, tab_summary = st.tabs(
        ["📝 Дневен дневник", "📚 История", "📊 Справка"]
    )

    with tab_register:
        classes = get_classes()
        if not classes:
            st.info("Добавете ученици.")
        else:
            selected_class = st.selectbox("Клас", classes, key="attendance_class")
            selected_date = st.date_input("Дата", value=date.today(), key="attendance_date")
            students = get_students(selected_class)

            existing = query_df(
                "SELECT * FROM attendance WHERE attendance_date=?",
                (selected_date.isoformat(),),
            )
            existing_map = {
                int(row["student_id"]): row["status"]
                for _, row in existing.iterrows()
            }

            attendance_df = pd.DataFrame(
                {
                    "student_id": students["id"].astype(int),
                    "Ученик": students["first_name"] + " " + students["last_name"],
                    "Статус": [
                        existing_map.get(int(student_id), "Присъства")
                        for student_id in students["id"]
                    ],
                    "Бележка": [
                        (
                            existing.loc[
                                existing["student_id"] == int(student_id), "note"
                            ].iloc[0]
                            if not existing.empty
                            and int(student_id) in existing_map
                            and not existing.loc[
                                existing["student_id"] == int(student_id), "note"
                            ].empty
                            else ""
                        )
                        for student_id in students["id"]
                    ],
                }
            )

            edited = st.data_editor(
                attendance_df,
                hide_index=True,
                use_container_width=True,
                disabled=["student_id", "Ученик"],
                column_config={
                    "student_id": None,
                    "Статус": st.column_config.SelectboxColumn(
                        "Статус",
                        options=[
                            "Присъства",
                            "Отсъства",
                            "Закъснява",
                            "Извинено отсъствие",
                        ],
                    ),
                    "Бележка": st.column_config.TextColumn("Бележка"),
                },
                key=f"attendance_editor_{selected_class}_{selected_date}",
            )

            if st.button("💾 Запази дневника", use_container_width=True):
                for _, row in edited.iterrows():
                    execute(
                        """
                        INSERT INTO attendance
                        (student_id, attendance_date, status, note)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(student_id, attendance_date)
                        DO UPDATE SET status=excluded.status, note=excluded.note
                        """,
                        (
                            int(row["student_id"]),
                            selected_date.isoformat(),
                            str(row["Статус"]),
                            str(row["Бележка"] or ""),
                        ),
                    )
                st.success("Дневникът е запазен.")
                st.rerun()

    with tab_history:
        history = query_df(
            """
            SELECT a.attendance_date, s.first_name, s.last_name,
                   s.class_name, a.status, a.note
            FROM attendance a
            JOIN students s ON s.id=a.student_id
            ORDER BY a.attendance_date DESC, s.last_name
            """
        )
        if history.empty:
            st.info("Все още няма записани присъствия.")
        else:
            class_filter = st.selectbox(
                "Филтър по клас",
                ["Всички класове"] + get_classes(),
                key="attendance_history_class",
            )
            if class_filter != "Всички класове":
                history = history[history["class_name"] == class_filter]
            history["Ученик"] = history["first_name"] + " " + history["last_name"]
            history = history[
                ["attendance_date", "Ученик", "class_name", "status", "note"]
            ]
            history.columns = ["Дата", "Ученик", "Клас", "Статус", "Бележка"]
            st.dataframe(history, use_container_width=True, hide_index=True)

    with tab_summary:
        summary = query_df(
            """
            SELECT s.id, s.first_name, s.last_name, s.class_name,
                   COUNT(a.id) AS recorded_days,
                   SUM(CASE WHEN a.status='Присъства' THEN 1 ELSE 0 END) AS present,
                   SUM(CASE WHEN a.status='Отсъства' THEN 1 ELSE 0 END) AS absent,
                   SUM(CASE WHEN a.status='Закъснява' THEN 1 ELSE 0 END) AS late,
                   SUM(CASE WHEN a.status='Извинено отсъствие' THEN 1 ELSE 0 END) AS excused
            FROM students s
            LEFT JOIN attendance a ON s.id=a.student_id
            GROUP BY s.id
            ORDER BY s.class_name, s.last_name
            """
        )
        if not summary.empty:
            summary["Ученик"] = summary["first_name"] + " " + summary["last_name"]
            summary["Присъствие %"] = np.where(
                summary["recorded_days"] > 0,
                (
                    summary["present"].fillna(0)
                    + summary["late"].fillna(0)
                ) / summary["recorded_days"] * 100,
                np.nan,
            )
            display = summary[
                ["Ученик", "class_name", "present", "absent", "late",
                 "excused", "recorded_days", "Присъствие %"]
            ].copy()
            display.columns = [
                "Ученик", "Клас", "Присъствал", "Отсъствал",
                "Закъснял", "Извинени", "Записани дни", "Присъствие %",
            ]
            display["Присъствие %"] = display["Присъствие %"].round(1)
            st.dataframe(display, use_container_width=True, hide_index=True)


# ============================================================
# ANALYTICS
# ============================================================

def show_analytics():
    page_header(
        "Анализи и справки",
        "Вижте представянето на учениците, предметите и целия клас.",
    )

    classes = ["Всички класове"] + get_classes()
    selected_class = st.selectbox("Анализ за клас", classes)
    averages = get_student_averages(selected_class)

    grades = query_df(
        """
        SELECT g.*, s.first_name, s.last_name, s.class_name
        FROM grades g JOIN students s ON s.id=g.student_id
        """
    )
    if selected_class != "Всички класове":
        grades = grades[grades["class_name"] == selected_class]

    graded_students = averages[averages["average"].notna()]
    overall = grades["grade"].mean() if not grades.empty else None

    metric_row(
        [
            ("Ученици", len(averages), None),
            ("Ученици с оценки", len(graded_students), None),
            ("Среден успех", f"{overall:.2f}" if overall is not None else "—", None),
            ("Общо оценки", len(grades), None),
        ]
    )

    st.write("")
    left, right = st.columns(2)

    with left:
        st.subheader("📈 Среден успех по предмет")
        if not grades.empty:
            by_subject = (
                grades.groupby("subject")["grade"]
                .mean()
                .reset_index()
                .sort_values("grade", ascending=False)
            )
            fig = px.bar(
                by_subject,
                x="subject",
                y="grade",
                text=by_subject["grade"].round(2),
                color="grade",
                color_continuous_scale="Purples",
                range_y=[2, 6],
            )
            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                yaxis_title="Средна оценка",
                xaxis_title="Предмет",
                coloraxis_showscale=False,
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Няма оценки за анализ.")

    with right:
        st.subheader("📊 Разпределение по оценки")
        if not grades.empty:
            counts = (
                grades["grade"].value_counts()
                .sort_index()
                .reset_index()
            )
            counts.columns = ["Оценка", "Брой"]
            fig = px.pie(
                counts,
                names="Оценка",
                values="Брой",
                hole=0.55,
                template="plotly_dark",
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                legend_title="Оценка",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Няма данни.")

    st.subheader("🏆 Класация на учениците")
    if not graded_students.empty:
        ranking = graded_students.copy()
        ranking["Ученик"] = ranking["first_name"] + " " + ranking["last_name"]
        ranking = ranking.sort_values("average", ascending=False)
        ranking["Място"] = range(1, len(ranking) + 1)
        ranking["Среден успех"] = ranking["average"].round(2)
        ranking = ranking[
            ["Място", "Ученик", "class_name", "Среден успех", "grade_count"]
        ]
        ranking.columns = [
            "Място", "Ученик", "Клас", "Среден успех", "Брой оценки"
        ]
        st.dataframe(ranking, use_container_width=True, hide_index=True)

        st.subheader("⚠️ Ученици, които може да имат нужда от подкрепа")
        support = graded_students[
            graded_students["average"] < 3.50
        ].copy()
        if support.empty:
            st.success("Няма ученици със среден успех под 3.50 в избрания обхват.")
        else:
            support["Ученик"] = support["first_name"] + " " + support["last_name"]
            support["Среден успех"] = support["average"].round(2)
            st.dataframe(
                support[["Ученик", "class_name", "Среден успех", "grade_count"]],
                use_container_width=True,
                hide_index=True,
            )
    else:
        st.info("Няма достатъчно оценки за класация.")

    st.subheader("📚 Успех по ученик и предмет")
    if not grades.empty:
        pivot = grades.pivot_table(
            index=["first_name", "last_name"],
            columns="subject",
            values="grade",
            aggfunc="mean",
        ).round(2)
        pivot.index = [f"{a} {b}" for a, b in pivot.index]
        pivot.index.name = "Ученик"
        st.dataframe(pivot, use_container_width=True)

    st.subheader("📅 Развитие на оценките във времето")
    if not grades.empty:
        timeline = grades.copy()
        timeline["grade_date"] = pd.to_datetime(timeline["grade_date"])
        timeline = (
            timeline.groupby("grade_date")["grade"]
            .mean()
            .reset_index()
            .sort_values("grade_date")
        )
        fig = px.line(
            timeline,
            x="grade_date",
            y="grade",
            markers=True,
            range_y=[2, 6],
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis_title="Дата",
            yaxis_title="Средна оценка за деня",
        )
        st.plotly_chart(fig, use_container_width=True)


# ============================================================
# EXPORTS AND BACKUP
# ============================================================

def show_reports():
    page_header(
        "Отчети и архив",
        "Изтегляйте справки и създавайте резервни копия на данните.",
    )

    tables = {
        "Ученици": "SELECT * FROM students",
        "Оценки": """
            SELECT g.id, s.first_name, s.last_name, s.class_name,
                   g.subject, g.grade, g.assessment_type,
                   g.assessment_name, g.grade_date, g.comment
            FROM grades g JOIN students s ON s.id=g.student_id
        """,
        "Домашни работи": "SELECT * FROM homework",
        "Присъствия": """
            SELECT a.*, s.first_name, s.last_name, s.class_name
            FROM attendance a JOIN students s ON s.id=a.student_id
        """,
    }

    for label, sql in tables.items():
        df = query_df(sql)
        st.subheader(label)
        st.download_button(
            f"⬇️ Изтегли {label} като CSV",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"classroomos_{label.lower().replace(' ', '_')}.csv",
            mime="text/csv",
            key=f"download_{label}",
        )

    st.divider()
    st.subheader("🗄️ Резервно копие на базата данни")
    st.write(
        "Изтегли пълно копие на базата. То съдържа учениците, оценките, "
        "домашните работи, предаванията и присъствията."
    )

    if os.path.exists(DB_FILE):
        with open(DB_FILE, "rb") as file:
            st.download_button(
                "⬇️ Изтегли пълно резервно копие",
                data=file.read(),
                file_name=f"classroomos_backup_{date.today().isoformat()}.db",
                mime="application/octet-stream",
            )

    st.warning(
        "При възстановяване от резервно копие текущите данни ще бъдат заменени. "
        "Направи ново копие преди това."
    )
    backup_file = st.file_uploader(
        "Избери резервно копие (.db)",
        type=["db"],
        key="restore_db",
    )
    confirm_restore = st.checkbox("Разбирам, че възстановяването заменя текущата база.")
    if st.button("Възстанови резервно копие", disabled=not (backup_file and confirm_restore)):
        try:
            content = backup_file.getvalue()
            temp_path = DB_FILE + ".restore_test"
            with open(temp_path, "wb") as file:
                file.write(content)

            test_conn = sqlite3.connect(temp_path)
            test_conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            test_conn.close()

            with open(DB_FILE, "wb") as file:
                file.write(content)

            os.remove(temp_path)
            st.success("Базата е възстановена. Презареди приложението.")
            st.rerun()
        except Exception as error:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            st.error(f"Неуспешно възстановяване: {error}")


# ============================================================
# LOCAL QWEN CHATBOT
# ============================================================

def get_classroom_context():
    students = get_students()
    grades = query_df(
        """
        SELECT s.first_name, s.last_name, s.class_name,
               g.subject, g.grade, g.grade_date, g.assessment_type
        FROM grades g JOIN students s ON s.id=g.student_id
        ORDER BY g.grade_date DESC
        """
    )
    homework = query_df("SELECT * FROM homework ORDER BY due_date")
    attendance = query_df(
        """
        SELECT s.first_name, s.last_name, s.class_name,
               a.attendance_date, a.status
        FROM attendance a JOIN students s ON s.id=a.student_id
        ORDER BY a.attendance_date DESC
        """
    )

    averages = get_student_averages()

    return {
        "students": students.to_dict("records"),
        "grades": grades.to_dict("records"),
        "homework": homework.to_dict("records"),
        "attendance": attendance.to_dict("records"),
        "averages": averages.to_dict("records"),
    }


def local_teacher_answer(question):
    """
    Local data-aware fallback. It does not pretend to be an LLM.
    It answers common classroom questions using the real SQLite database.
    """
    q = question.lower().strip()
    students = get_students()
    grades = query_df(
        """
        SELECT g.*, s.first_name, s.last_name, s.class_name
        FROM grades g JOIN students s ON s.id=g.student_id
        """
    )
    averages = get_student_averages()
    homework = query_df("SELECT * FROM homework")
    attendance = query_df("SELECT * FROM attendance")

    if any(word in q for word in ["най-доб", "първен", "топ учен", "best student", "top student"]):
        valid = averages[averages["average"].notna()]
        if valid.empty:
            return "Все още няма въведени оценки, за да определя най-добрия среден успех."
        row = valid.iloc[0]
        return (
            f"В момента най-висок среден успех има {row['first_name']} "
            f"{row['last_name']} от {row['class_name']} — "
            f"{row['average']:.2f}, на база {int(row['grade_count'])} оценки."
        )

    if any(word in q for word in ["среден успех", "средно аритметично", "average", "mean"]):
        if grades.empty:
            return "Няма въведени оценки, от които да изчисля среден успех."
        average = grades["grade"].mean()
        return (
            f"Средният успех на всички въведени оценки е {average:.2f}. "
            f"Изчислението е сборът на всички оценки, разделен на броя им "
            f"({len(grades)} оценки)."
        )

    if any(word in q for word in ["колко учени", "брой учени", "students", "ученици"]):
        if students.empty:
            return "Все още няма добавени ученици."
        counts = students.groupby("class_name").size().to_dict()
        breakdown = ", ".join(f"{key}: {value}" for key, value in counts.items())
        return f"В системата има {len(students)} ученици. По класове: {breakdown}."

    if any(word in q for word in ["домаш", "homework", "задач"]):
        if homework.empty:
            return "Няма създадени домашни работи."
        today = date.today().isoformat()
        overdue = homework[homework["due_date"] < today]
        upcoming = homework[homework["due_date"] >= today]
        lines = [
            f"Общо домашни работи: {len(homework)}.",
            f"С изтекъл срок: {len(overdue)}.",
            f"С предстоящ или днешен срок: {len(upcoming)}.",
        ]
        if not upcoming.empty:
            next_item = upcoming.sort_values("due_date").iloc[0]
            lines.append(
                f"Най-близък срок: {next_item['title']} "
                f"({next_item['subject']}) — {next_item['due_date']}."
            )
        return " ".join(lines)

    if any(word in q for word in ["отсъств", "присъств", "attendance", "absence"]):
        if attendance.empty:
            return "Няма въведени данни за присъствия."
        absent = int((attendance["status"] == "Отсъства").sum())
        late = int((attendance["status"] == "Закъснява").sum())
        present = int((attendance["status"] == "Присъства").sum())
        excused = int((attendance["status"] == "Извинено отсъствие").sum())
        return (
            f"Записани са {len(attendance)} присъствия/отсъствия: "
            f"{present} присъствия, {absent} отсъствия, {late} закъснения "
            f"и {excused} извинени отсъствия."
        )

    if any(word in q for word in ["слаби", "подкреп", "ниски оценки", "struggling"]):
        valid = averages[averages["average"].notna()]
        support = valid[valid["average"] < 3.50]
        if support.empty:
            return "Няма ученици със среден успех под 3.50 според наличните оценки."
        names = [
            f"{row['first_name']} {row['last_name']} ({row['average']:.2f})"
            for _, row in support.iterrows()
        ]
        return "Ученици, които може да имат нужда от допълнителна подкрепа: " + ", ".join(names)

    if any(word in q for word in ["оценки", "grades", "оценка"]):
        if grades.empty:
            return "Няма въведени оценки."
        return (
            f"В дневника има {len(grades)} оценки. "
            f"Най-високата е {grades['grade'].max():.0f}, "
            f"най-ниската е {grades['grade'].min():.0f}, "
            f"а средната е {grades['grade'].mean():.2f}."
        )

    return (
        "Мога да отговоря на въпроси за учениците, средния успех, най-добрия ученик, "
        "оценките, домашните работи и присъствията. Например: "
        "„Кой има най-висок среден успех?“ или „Колко ученици има в системата?“ "
        "За свободен разговор зареди локалния Qwen модел от настройките на чатбота."
    )


def load_qwen_model():
    """
    Downloads and loads Alibaba's Qwen model locally through ModelScope.
    No API key is used. The first download requires internet access.
    """
    from modelscope import snapshot_download
    from transformers import AutoTokenizer, AutoModelForCausalLM

    model_id = "Qwen/Qwen2.5-0.5B-Instruct"

    local_dir = snapshot_download(model_id)

    tokenizer = AutoTokenizer.from_pretrained(
        local_dir,
        trust_remote_code=True,
    )

    model = AutoModelForCausalLM.from_pretrained(
        local_dir,
        torch_dtype="auto",
        device_map="auto",
        trust_remote_code=True,
    )

    return tokenizer, model


def ask_qwen(question, context):
    tokenizer = st.session_state.qwen_tokenizer
    model = st.session_state.qwen_model

    system_prompt = """
Ти си ClassroomOS Teacher Assistant — помощник на учител.
Отговаряй ясно, полезно и професионално на български или на езика на въпроса.
Използвай предоставените данни от дневника, когато въпросът е за конкретни ученици,
оценки, домашни работи или присъствия.
Не измисляй оценки, ученици, факти или статистики.
Ако информацията не присъства в данните, кажи го ясно.
При математически въпроси обяснявай как е направено изчислението.
Можеш да помагаш с идеи за уроци, тестове и упражнения.
Не променяй базата данни и не твърди, че си записал нещо.
"""

    # Keep the context compact enough for a small local model.
    compact_context = {
        "students": context["students"][:80],
        "averages": context["averages"][:80],
        "grades": context["grades"][:120],
        "homework": context["homework"][:50],
        "attendance": context["attendance"][:100],
    }

    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": (
                "Актуални данни от дневника:\n"
                + json.dumps(compact_context, ensure_ascii=False, default=str)
                + "\n\nВъпрос на учителя: "
                + question
            ),
        },
    ]

    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

    import torch

    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=350,
            do_sample=True,
            temperature=0.65,
            top_p=0.9,
            repetition_penalty=1.1,
        )

    generated = output[0][inputs["input_ids"].shape[-1]:]
    return tokenizer.decode(generated, skip_special_tokens=True).strip()


def show_chatbot():
    page_header(
        "AI Teacher Assistant",
        "Вашият дигитален помощник за въпроси, анализи и идеи за преподаване.",
    )

    with st.expander("⚙️ Настройки на локалния AI модел", expanded=False):
        st.write(
            "Използва се Qwen2.5-0.5B-Instruct от Alibaba. Моделът работи локално "
            "на компютъра ви, без платен API и без API ключ. Първото зареждане "
            "изисква интернет, за да се изтеглят файловете на модела."
        )
        st.warning(
            "Локалният модел използва RAM/паметта на компютъра. Ако компютърът "
            "не може да го зареди, чатът ще продължи да работи с вградения "
            "помощник за въпроси към дневника."
        )

        if st.session_state.get("qwen_model") is not None:
            st.success("Qwen е зареден и готов за работа.")
        else:
            st.info("Qwen още не е зареден. В момента е активен локалният fallback помощник.")

        if st.button("⬇️ Изтегли и зареди Qwen локално", use_container_width=True):
            try:
                with st.spinner(
                    "Изтегляне и зареждане на Qwen... Първото стартиране може да отнеме време."
                ):
                    tokenizer, model = load_qwen_model()
                    st.session_state.qwen_tokenizer = tokenizer
                    st.session_state.qwen_model = model
                st.success("Qwen е зареден успешно.")
                st.rerun()
            except Exception as error:
                st.session_state.qwen_model = None
                st.session_state.qwen_tokenizer = None
                st.error(
                    "Qwen не успя да се зареди. Провери интернет връзката, "
                    "свободната памет и инсталираните библиотеки. Вграденият "
                    f"помощник остава активен. Подробности: {error}"
                )

        if st.button("Изчисти разговора"):
            st.session_state.chat_messages = []
            st.rerun()

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    st.markdown(
        """
        <div class="info-card">
            <div class="info-card-title">Можете да попитате например:</div>
            <div>🏆 Кой ученик има най-висок среден успех?</div>
            <div>📊 Какъв е средният успех на класа?</div>
            <div>📚 Колко домашни работи са просрочени?</div>
            <div>📅 Колко отсъствия има общо?</div>
            <div>🧠 Направи ми идея за урок по математика.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Напиши въпрос към AI Teacher Assistant...")
    if question:
        st.session_state.chat_messages.append(
            {"role": "user", "content": question}
        )

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Подготвям отговор..."):
                try:
                    context = get_classroom_context()
                    if st.session_state.get("qwen_model") is not None:
                        answer = ask_qwen(question, context)
                        if not answer:
                            answer = local_teacher_answer(question)
                    else:
                        answer = local_teacher_answer(question)
                except Exception as error:
                    answer = (
                        "Възникна проблем при AI отговора. Използвам резервния "
                        "помощник за данните от дневника.\n\n"
                        + local_teacher_answer(question)
                        + f"\n\nТехническа информация: {error}"
                    )

                st.markdown(answer)

        st.session_state.chat_messages.append(
            {"role": "assistant", "content": answer}
        )


# ============================================================
# SIDEBAR AND APP NAVIGATION
# ============================================================

def main():
    if "qwen_model" not in st.session_state:
        st.session_state.qwen_model = None
        st.session_state.qwen_tokenizer = None

    with st.sidebar:
        st.markdown(
            """
            <div style="padding: 12px 4px 20px 4px;">
                <div style="font-size: 27px; font-weight: 800; color: white;">
                    🎓 Classroom<span style="color:#9a8cff;">OS</span>
                </div>
                <div style="color:#8f9dbb; font-size:12px;">
                    TEACHER MANAGEMENT SYSTEM
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.divider()
        st.markdown('<div class="section-label">Основно меню</div>', unsafe_allow_html=True)

        pages = {
            "🏠 Начало": show_dashboard,
            "👨‍🎓 Ученици": show_students,
            "📒 Електронен дневник": show_gradebook,
            "📚 Домашни работи": show_homework,
            "📅 Присъствия": show_attendance,
            "📊 Анализи": show_analytics,
            "🤖 AI Teacher": show_chatbot,
            "📁 Отчети и архив": show_reports,
        }

        selected_page = st.radio(
            "Навигация",
            list(pages.keys()),
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown('<div class="section-label">Бърза информация</div>', unsafe_allow_html=True)

        student_count = len(get_students())
        grade_count = int(
            query_df("SELECT COUNT(*) AS n FROM grades").iloc[0]["n"]
        )
        st.caption(f"👨‍🎓 Ученици: **{student_count}**")
        st.caption(f"📝 Оценки: **{grade_count}**")
        st.caption(f"📆 {date.today().strftime('%d.%m.%Y')}")

        st.divider()
        with st.expander("🧪 Примерни данни"):
            st.caption(
                "Можеш да добавиш примерни ученици и оценки, за да разгледаш "
                "функциите. Това се прави само ако базата няма ученици."
            )
            if st.button("Добави примерни данни", use_container_width=True):
                add_demo_data()
                st.success("Примерните данни са добавени.")
                st.rerun()

    pages[selected_page]()


if __name__ == "__main__":
    main()
