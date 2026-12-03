import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
import random
import re
import html

# =========================================================
# CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="ClassroomOS | Teacher Dashboard",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB_FILE = Path(__file__).parent / "classroomos_v2.db"

# =========================================================
# DESIGN
# =========================================================

# ----------------------------- Styling --------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

:root {
    color-scheme: dark;
    --text-color: #f1f5ff;
    --background-color: #0b1020;
    --secondary-background-color: #131c31;
    --primary-color: #987cff;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
    background: #0b1020;
    color: #f1f5ff;
}

/* FIX: make all normal text readable */
.stApp p,
.stApp span,
.stApp label,
.stApp li,
.stApp small,
.stApp strong,
.stApp b,
.stApp div,
.stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stCaption"],
.stApp [data-testid="stText"],
[data-testid="stSidebar"] * {
    color: #e8edff;
}

/* Headings */
h1, h2, h3, h4, h5, h6,
.stApp h1, .stApp h2, .stApp h3,
.stApp h4, .stApp h5, .stApp h6 {
    color: #ffffff !important;
    font-family: 'Manrope', sans-serif !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#111a31 0%,#101629 100%);
    border-right: 1px solid #25304a;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label {
    color: #e8edff !important;
}

/* Inputs, text boxes and dropdowns */
.stApp input,
.stApp textarea,
.stApp [data-baseweb="input"] input,
.stApp [data-baseweb="textarea"] textarea {
    color: #ffffff !important;
    background-color: #17223b !important;
    -webkit-text-fill-color: #ffffff !important;
    caret-color: #ffffff !important;
}

.stApp input::placeholder,
.stApp textarea::placeholder {
    color: #9eaccb !important;
    -webkit-text-fill-color: #9eaccb !important;
}

.stApp [data-baseweb="select"] *,
.stApp [data-baseweb="popover"] *,
.stApp [role="option"] {
    color: #f1f5ff !important;
}

.stApp [data-baseweb="select"] > div {
    background-color: #17223b !important;
}

/* Radio buttons and checkboxes */
.stApp [data-testid="stRadio"] label,
.stApp [data-testid="stCheckbox"] label,
.stApp [data-testid="stToggle"] label {
    color: #e8edff !important;
}

/* Buttons */
.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button {
    color: #ffffff !important;
    background-color: #26345b;
    border: 1px solid #4756a0;
    border-radius: 10px;
    font-weight: 700;
}

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(100deg,#6657e8,#8a5cf6);
    color: #ffffff !important;
    border: 0;
}

/* Metrics */
div[data-testid="stMetric"] {
    background: #17223b;
    border: 1px solid #2b3857;
    padding: 14px 16px;
    border-radius: 15px;
}
div[data-testid="stMetricLabel"],
div[data-testid="stMetricLabel"] * {
    color: #c4cde5 !important;
}
div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] * {
    color: #ffffff !important;
}
div[data-testid="stMetricDelta"] * {
    color: #b8c5e8 !important;
}

/* Data tables */
[data-testid="stDataFrame"],
[data-testid="stDataEditor"] {
    border: 1px solid #293653;
    border-radius: 12px;
}
[data-testid="stDataFrame"] *,
[data-testid="stDataEditor"] * {
    color: #edf2ff !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
}
.stTabs [data-baseweb="tab"] {
    color: #cbd5ef !important;
}
.stTabs [aria-selected="true"] {
    color: #ffffff !important;
}

/* Expanders */
[data-testid="stExpander"] {
    background: #131c31;
    border: 1px solid #293653;
    border-radius: 12px;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary span {
    color: #ffffff !important;
}

/* Alerts and notifications */
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
    color: #ffffff !important;
}

/* Chat */
[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] span {
    color: #f1f5ff !important;
}
[data-testid="stChatInput"] textarea {
    color: #ffffff !important;
    background: #17223b !important;
}

/* File upload */
[data-testid="stFileUploader"],
[data-testid="stFileUploader"] * {
    color: #e8edff !important;
}

/* Custom app cards */
.hero {
    background: linear-gradient(120deg,#202c52 0%,#252052 55%,#3b2465 100%);
    border: 1px solid #42416f;
    border-radius: 22px;
    padding: 25px 28px;
    margin-bottom: 22px;
}
.hero-kicker { color:#c5ceff !important; font-size:12px; font-weight:700; letter-spacing:.13em; text-transform:uppercase; }
.hero-title { font-family:Manrope,sans-serif; font-size:31px; font-weight:800; margin:5px 0 4px; color:#ffffff !important; }
.hero-sub { color:#e0e5ff !important; font-size:14px; }

.metric-card {
    background:linear-gradient(145deg,#17223b,#141b30);
    border:1px solid #2b3857;
    border-radius:17px;
    padding:17px 18px;
    min-height:115px;
}
.metric-label { color:#c1cbea !important; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:.07em; }
.metric-value { color:#ffffff !important; font-family:Manrope,sans-serif; font-size:29px; font-weight:800; margin-top:5px; }
.metric-foot { color:#b0bddb !important; font-size:12px; margin-top:3px; }

.panel {
    background:#131c31;
    border:1px solid #293653;
    border-radius:18px;
    padding:18px 20px;
}
.small-muted { color:#b4c0dc !important; font-size:13px; }
.pill {
    display:inline-block;
    padding:5px 10px;
    border-radius:30px;
    background:#26345b;
    color:#e0e5ff !important;
    font-size:11px;
    font-weight:700;
}

a { color:#b7a5ff !important; }
hr { border-color:#293653; }
.block-container { padding-top:1.6rem; padding-bottom:3rem; max-width:1500px; }
[data-testid="stHeader"] { background:rgba(11,16,32,.85); }

</style>
""", unsafe_allow_html=True)


# =========================================================
# DATABASE
# =========================================================

@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_database():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            email TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            grade REAL NOT NULL CHECK(grade >= 2 AND grade <= 6),
            grade_type TEXT NOT NULL,
            description TEXT,
            grade_date TEXT NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS homework (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT NOT NULL,
            class_name TEXT NOT NULL,
            description TEXT,
            assigned_date TEXT NOT NULL,
            due_date TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            homework_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Не е предадено',
            score REAL,
            feedback TEXT,
            submitted_date TEXT,
            UNIQUE(homework_id, student_id),
            FOREIGN KEY(homework_id) REFERENCES homework(id) ON DELETE CASCADE,
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL,
            note TEXT,
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );
        """)


def query_df(sql, params=()):
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def execute(sql, params=()):
    with get_connection() as conn:
        cursor = conn.execute(sql, params)
        return cursor.lastrowid


# =========================================================
# AUTOMATIC DEMO DATA
# =========================================================

def seed_demo_data():
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]

        # Add sample data only once, when the database is empty.
        if count > 0:
            return

        students = [
            ("Александър", "Петров", "8А", "alex.petrov@example.com"),
            ("Мария", "Иванова", "8А", "maria.ivanova@example.com"),
            ("Георги", "Димитров", "8А", "georgi.dimitrov@example.com"),
            ("Елена", "Георгиева", "8А", "elena.georgieva@example.com"),
            ("Николай", "Стоянов", "8А", "nikolay.stoyanov@example.com"),
            ("Виктория", "Николова", "8А", "victoria.nikolova@example.com"),
            ("Даниел", "Тодоров", "8Б", "daniel.todorov@example.com"),
            ("София", "Павлова", "8Б", "sofia.pavlova@example.com"),
            ("Иван", "Колев", "8Б", "ivan.kolev@example.com"),
            ("Габриела", "Маринова", "8Б", "gabriela.marinova@example.com"),
            ("Борис", "Ангелов", "8Б", "boris.angelov@example.com"),
            ("Никол", "Василева", "8Б", "nikol.vasileva@example.com"),
        ]

        student_ids = []

        for first, last, class_name, email in students:
            cursor = conn.execute("""
                INSERT INTO students
                (first_name, last_name, class_name, email, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (first, last, class_name, email, date.today().isoformat()))
            student_ids.append(cursor.lastrowid)

        subjects = ["Математика", "Български език", "Английски език", "История", "Биология"]

        # Give students different grade profiles.
        profiles = [
            [6, 6, 5.75, 6, 5.50],
            [5.50, 6, 6, 5.75, 6],
            [4, 4.50, 5, 4.50, 4],
            [5, 5.50, 5, 5.75, 5.50],
            [3, 3.50, 4, 3.50, 4],
            [5.75, 5.50, 6, 5.50, 6],
            [4.50, 5, 4, 4.50, 5],
            [6, 5.75, 6, 6, 5.75],
            [3.50, 4, 3, 4, 3.50],
            [5, 4.50, 5.50, 5, 5],
            [4, 3.50, 4.50, 4, 4.50],
            [5.50, 5.75, 5.50, 6, 5.75],
        ]

        descriptions = [
            "Контролно", "Домашна работа", "Устно изпитване",
            "Тест", "Проект", "Класна работа"
        ]

        for index, student_id in enumerate(student_ids):
            for subject_index, subject in enumerate(subjects):
                base = profiles[index][subject_index]

                for attempt in range(3):
                    variation = [0, -0.25, 0.25][attempt]
                    grade = max(2, min(6, base + variation))
                    grade = round(grade * 4) / 4

                    grade_date = (
                        date.today() - timedelta(days=random.randint(2, 55))
                    ).isoformat()

                    conn.execute("""
                        INSERT INTO grades
                        (student_id, subject, grade, grade_type, description, grade_date)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        student_id,
                        subject,
                        grade,
                        descriptions[attempt % len(descriptions)],
                        f"Примерна оценка по {subject}",
                        grade_date
                    ))

        homework_items = [
            ("Уравнения с едно неизвестно", "Математика", "8А",
             "Решете задачи 1–12 от учебника.", 5),
            ("Есе: Моят любим герой", "Български език", "8А",
             "Напишете есе от 250–300 думи.", 2),
            ("Past Simple exercises", "Английски език", "8Б",
             "Попълнете упражненията от работния лист.", 4),
            ("Средновековна България", "История", "8Б",
             "Направете кратко резюме на урока.", 1),
            ("Клетката и нейните органели", "Биология", "8А",
             "Научете основните органели на клетката.", 3),
            ("Геометрични фигури", "Математика", "8Б",
             "Решете задачите от стр. 82.", 7),
        ]

        homework_ids = []

        for title, subject, class_name, description, days_ago in homework_items:
            assigned = date.today() - timedelta(days=days_ago + 4)
            due = date.today() - timedelta(days=days_ago)

            cursor = conn.execute("""
                INSERT INTO homework
                (title, subject, class_name, description, assigned_date, due_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                title, subject, class_name, description,
                assigned.isoformat(), due.isoformat()
            ))
            homework_ids.append(cursor.lastrowid)

        for homework_id, item in zip(homework_ids, homework_items):
            class_name = item[2]
            class_students = [
                sid for sid, student in zip(student_ids, students)
                if student[2] == class_name
            ]

            for student_id in class_students:
                roll = random.random()

                if roll < 0.65:
                    status = "Предадено"
                    score = round(random.uniform(4, 6) * 4) / 4
                    submitted = date.today().isoformat()
                    feedback = "Добра работа!" if score >= 5 else "Има какво да се подобри."
                elif roll < 0.82:
                    status = "Закъсняло"
                    score = round(random.uniform(3, 5.5) * 4) / 4
                    submitted = date.today().isoformat()
                    feedback = "Предадено след срока."
                else:
                    status = "Не е предадено"
                    score = None
                    submitted = None
                    feedback = ""

                conn.execute("""
                    INSERT INTO submissions
                    (homework_id, student_id, status, score, feedback, submitted_date)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    homework_id, student_id, status,
                    score, feedback, submitted
                ))

        # Add attendance history for the last 20 school days.
        for student_id in student_ids:
            for days_ago in range(1, 29):
                school_day = date.today() - timedelta(days=days_ago)

                if school_day.weekday() >= 5:
                    continue

                roll = random.random()
                if roll < 0.91:
                    status = "Присъствал"
                elif roll < 0.97:
                    status = "Отсъствал"
                else:
                    status = "Закъснял"

                conn.execute("""
                    INSERT INTO attendance
                    (student_id, attendance_date, status, note)
                    VALUES (?, ?, ?, ?)
                """, (
                    student_id,
                    school_day.isoformat(),
                    status,
                    ""
                ))


# =========================================================
# DATA HELPERS
# =========================================================

def get_students():
    return query_df("""
        SELECT * FROM students
        ORDER BY class_name, last_name, first_name
    """)


def get_student_name(student_id):
    df = query_df(
        "SELECT first_name, last_name FROM students WHERE id = ?",
        (student_id,)
    )
    if df.empty:
        return "Неизвестен ученик"
    return f"{df.iloc[0]['first_name']} {df.iloc[0]['last_name']}"


def get_grade_statistics():
    return query_df("""
        SELECT
            s.id,
            s.first_name,
            s.last_name,
            s.class_name,
            COUNT(g.id) AS grade_count,
            ROUND(AVG(g.grade), 2) AS average_grade,
            MIN(g.grade) AS lowest_grade,
            MAX(g.grade) AS highest_grade
        FROM students s
        LEFT JOIN grades g ON s.id = g.student_id
        GROUP BY s.id
        ORDER BY average_grade DESC
    """)


def get_all_grades():
    return query_df("""
        SELECT
            g.id,
            s.first_name || ' ' || s.last_name AS student,
            s.class_name,
            g.subject,
            g.grade,
            g.grade_type,
            g.description,
            g.grade_date
        FROM grades g
        JOIN students s ON s.id = g.student_id
        ORDER BY g.grade_date DESC, g.id DESC
    """)


def student_options():
    students = get_students()
    return {
        f"{row.first_name} {row.last_name} — {row.class_name} (ID {row.id})": row.id
        for row in students.itertuples()
    }


def class_options():
    students = get_students()
    return sorted(students["class_name"].dropna().unique().tolist())


def format_average(value):
    if pd.isna(value):
        return "Няма оценки"
    return f"{float(value):.2f}"


def get_homework_overview():
    return query_df("""
        SELECT
            h.id,
            h.title,
            h.subject,
            h.class_name,
            h.description,
            h.assigned_date,
            h.due_date,
            COUNT(sub.id) AS total_students,
            SUM(CASE WHEN sub.status = 'Предадено' THEN 1 ELSE 0 END) AS submitted,
            SUM(CASE WHEN sub.status = 'Закъсняло' THEN 1 ELSE 0 END) AS late,
            SUM(CASE WHEN sub.status = 'Не е предадено' OR sub.status IS NULL THEN 1 ELSE 0 END) AS missing
        FROM homework h
        LEFT JOIN submissions sub ON h.id = sub.homework_id
        GROUP BY h.id
        ORDER BY h.due_date DESC
    """)


# =========================================================
# CHATBOT - STREAMLIT CHAT UI + PYTHON LOGIC
# =========================================================

def chatbot_answer(question):
    q = question.lower().strip()

    students = get_students()
    grades = get_grade_statistics()
    all_grades = get_all_grades()
    homework = get_homework_overview()

    if students.empty:
        return "Все още няма добавени ученици."

    total_students = len(students)
    total_grades = len(all_grades)

    overall_average = all_grades["grade"].mean() if not all_grades.empty else 0

    # Best student
    ranked = grades.dropna(subset=["average_grade"]).sort_values(
        "average_grade", ascending=False
    )

    best = ranked.iloc[0] if not ranked.empty else None

    if any(word in q for word in ["най-доб", "отличник", "първенец", "топ ученик"]):
        if best is None:
            return "Все още няма достатъчно оценки, за да определя най-добрия ученик."

        return (
            f"🏆 **Най-добър ученик в момента:** "
            f"{best['first_name']} {best['last_name']} от {best['class_name']}.\n\n"
            f"Среден успех: **{best['average_grade']:.2f}** "
            f"от {int(best['grade_count'])} оценки."
        )

    # General averages
    if any(word in q for word in ["среден успех", "средно аритметично", "средна оценка", "средният успех"]):
        if not all_grades.empty:
            return (
                f"📊 Общият среден успех на всички ученици е **{overall_average:.2f}**.\n\n"
                f"Изчислен е от общо **{total_grades} оценки** "
                f"за **{total_students} ученици**."
            )
        return "Няма въведени оценки."

    # Student count
    if any(word in q for word in ["колко учени", "брой учени", "ученици имаме"]):
        counts = students.groupby("class_name").size()
        breakdown = "\n".join(
            [f"- **{class_name}:** {count} ученици" for class_name, count in counts.items()]
        )
        return f"В системата има **{total_students} ученици**.\n\n{breakdown}"

    # Class average
    class_match = re.search(r"\b(8[аабв]|[5-9][абв])\b", q)
    if class_match and any(word in q for word in ["клас", "среден", "средно", "успех", "оценки"]):
        requested_class = class_match.group(1).upper().replace("А", "А").replace("Б", "Б")
        class_students = students[students["class_name"].str.upper() == requested_class]
        if class_students.empty:
            return f"Не намерих клас {requested_class} в системата."

        ids = class_students["id"].tolist()
        class_grades = query_df(
            f"SELECT AVG(grade) AS avg, COUNT(*) AS cnt FROM grades WHERE student_id IN ({','.join(['?'] * len(ids))})",
            tuple(ids)
        )
        avg = class_grades.iloc[0]["avg"]
        cnt = class_grades.iloc[0]["cnt"]

        return (
            f"📚 Клас **{requested_class}** има **{len(class_students)} ученици**.\n\n"
            f"Среден успех: **{format_average(avg)}** "
            f"от общо **{int(cnt)} оценки**."
        )

    # Subject averages
    if any(word in q for word in ["предмет", "математика", "български", "английски", "история", "биология"]):
        subject_stats = all_grades.groupby("subject")["grade"].agg(["mean", "count"]).sort_values(
            "mean", ascending=False
        )
        lines = [
            f"- **{subject}:** {row['mean']:.2f} среден успех ({int(row['count'])} оценки)"
            for subject, row in subject_stats.iterrows()
        ]
        return "📖 **Среден успех по предмети:**\n\n" + "\n".join(lines)

    # Weakest students
    if any(word in q for word in ["най-слаб", "слаби учени", "ниски оценки", "изостава", "най-нисък"]):
        weakest = grades.dropna(subset=["average_grade"]).sort_values(
            "average_grade", ascending=True
        ).head(5)

        lines = [
            f"- **{row.first_name} {row.last_name} ({row.class_name})** — {row.average_grade:.2f}"
            for row in weakest.itertuples()
        ]
        return "⚠️ **Ученици, които имат нужда от допълнителна подкрепа:**\n\n" + "\n".join(lines)

    # Homework
    if any(word in q for word in ["домаш", "непредад", "не са предали", "закъсн"]):
        if homework.empty:
            return "Няма добавени домашни работи."

        lines = []
        for row in homework.head(8).itertuples():
            lines.append(
                f"- **{row.title} ({row.class_name})** — "
                f"предадени: {int(row.submitted or 0)}, "
                f"закъснели: {int(row.late or 0)}, "
                f"непредадени: {int(row.missing or 0)}"
            )
        return "📝 **Статус на домашните работи:**\n\n" + "\n".join(lines)

    # Attendance
    if any(word in q for word in ["отсъств", "отсъствия", "присъств", "закъсн"]):
        attendance = query_df("""
            SELECT s.first_name, s.last_name, s.class_name,
                   SUM(CASE WHEN a.status = 'Отсъствал' THEN 1 ELSE 0 END) AS absences,
                   SUM(CASE WHEN a.status = 'Закъснял' THEN 1 ELSE 0 END) AS late
            FROM students s
            LEFT JOIN attendance a ON s.id = a.student_id
            GROUP BY s.id
            ORDER BY absences DESC, late DESC
        """)
        lines = [
            f"- **{row.first_name} {row.last_name} ({row.class_name})** — "
            f"{int(row.absences or 0)} отсъствия, {int(row.late or 0)} закъснения"
            for row in attendance.head(8).itertuples()
        ]
        return "📅 **Справка за присъствията:**\n\n" + "\n".join(lines)

    # Search for a student by name
    for row in students.itertuples():
        full_name = f"{row.first_name} {row.last_name}".lower()
        if full_name in q or row.first_name.lower() in q or row.last_name.lower() in q:
            stat = grades[grades["id"] == row.id]

            if stat.empty:
                return f"Намерих **{full_name.title()}**, но все още няма оценки."

            student_stat = stat.iloc[0]
            student_grades = all_grades[all_grades["student"] == full_name.title()]

            subject_lines = []
            if not student_grades.empty:
                for subject, group in student_grades.groupby("subject"):
                    subject_lines.append(
                        f"- {subject}: **{group['grade'].mean():.2f}** средно"
                    )

            return (
                f"👤 **{full_name.title()}** — клас {row.class_name}\n\n"
                f"- Среден успех: **{student_stat['average_grade']:.2f}**\n"
                f"- Брой оценки: **{int(student_stat['grade_count'])}**\n"
                f"- Най-висока оценка: **{student_stat['highest_grade']}**\n"
                f"- Най-ниска оценка: **{student_stat['lowest_grade']}**\n\n"
                f"**По предмети:**\n" + ("\n".join(subject_lines) if subject_lines else "Няма данни.")
            )

    # Number of grades
    if "оцен" in q:
        return (
            f"В базата има **{total_grades} оценки**.\n\n"
            f"Общият среден успех е **{overall_average:.2f}**.\n\n"
            "Можеш да попиташ за конкретен ученик, клас или предмет."
        )

    # Default help
    return """
Здравей! Аз съм **ClassroomOS Assistant**. Мога да анализирам информацията в дневника.

Опитай да ме попиташ:

- 🏆 Кой е най-добрият ученик?
- 📊 Какъв е общият среден успех?
- 📚 Какъв е средният успех на 8А?
- ⚠️ Кои са учениците с най-ниски оценки?
- 📝 Кои домашни не са предадени?
- 📅 Кой има най-много отсъствия?
- 👤 Покажи информация за Мария Иванова.
- 📖 Кой предмет има най-висок среден успех?

**Важно:** Отговорите ми се изчисляват от данните в ClassroomOS. Не използвам външен AI модел.
"""


# =========================================================
# SHARED UI HELPERS
# =========================================================

def hero(title, subtitle, icon="🎓"):
    st.markdown(f"""
    <div class="hero">
        <h1>{icon} {title}</h1>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


def section(title):
    st.markdown(f'<div class="section-label">{title}</div>', unsafe_allow_html=True)


def show_empty(message):
    st.info(message)


# =========================================================
# DASHBOARD
# =========================================================

def page_dashboard():
    hero(
        "Teacher Dashboard",
        "Твоят централен контролен панел за ученици, оценки и учебен процес.",
        "🎓"
    )

    students = get_students()
    grades = get_all_grades()
    stats = get_grade_statistics()
    homework = get_homework_overview()

    attendance = query_df("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Отсъствал' THEN 1 ELSE 0 END) AS absences,
            SUM(CASE WHEN status = 'Закъснял' THEN 1 ELSE 0 END) AS late
        FROM attendance
    """)

    avg = grades["grade"].mean() if not grades.empty else 0
    best = stats.dropna(subset=["average_grade"]).head(1)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("👥 Ученици", len(students))
    c2.metric("📊 Общ среден успех", f"{avg:.2f}" if avg else "—")
    c3.metric("📝 Оценки", len(grades))
    c4.metric("📚 Домашни", len(homework))

    st.write("")

    left, right = st.columns([1.5, 1])

    with left:
        section("НАЙ-ДОБРИ УЧЕНИЦИ")
        if not stats.dropna(subset=["average_grade"]).empty:
            top = stats.dropna(subset=["average_grade"]).head(5).copy()
            top["Ученик"] = top["first_name"] + " " + top["last_name"]
            fig = px.bar(
                top,
                x="average_grade",
                y="Ученик",
                orientation="h",
                color="average_grade",
                color_continuous_scale=["#e87979", "#e7bd65", "#4ed6a3"],
                text="average_grade",
                labels={"average_grade": "Среден успех", "Ученик": ""}
            )
            fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
            fig.update_layout(
                height=330,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#dce0f5",
                coloraxis_showscale=False,
                margin=dict(l=10, r=35, t=15, b=10),
                xaxis=dict(range=[0, 6.8], gridcolor="#292f48"),
                yaxis=dict(autorange="reversed", gridcolor="rgba(0,0,0,0)")
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            show_empty("Все още няма оценки.")

    with right:
        section("СРЕДЕН УСПЕХ ПО ПРЕДМЕТ")
        if not grades.empty:
            subject = grades.groupby("subject", as_index=False)["grade"].mean()
            fig = px.pie(
                subject,
                names="subject",
                values="grade",
                hole=0.62,
                color_discrete_sequence=[
                    "#8276f5", "#48c9b0", "#e5ad64",
                    "#e8789a", "#5798e8", "#a58ce8"
                ]
            )
            fig.update_layout(
                height=330,
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#dce0f5",
                legend=dict(orientation="h", y=-0.15),
                margin=dict(l=10, r=10, t=15, b=35)
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            show_empty("Няма достатъчно данни.")

    st.write("")
    section("КЛАСОВЕ")

    if not students.empty:
        class_stats = []
        for class_name, group in students.groupby("class_name"):
            ids = group["id"].tolist()
            placeholders = ",".join(["?"] * len(ids))
            result = query_df(
                f"SELECT AVG(grade) AS avg FROM grades WHERE student_id IN ({placeholders})",
                tuple(ids)
            )
            class_stats.append({
                "Клас": class_name,
                "Ученици": len(group),
                "Среден успех": round(result.iloc[0]["avg"] or 0, 2)
            })

        st.dataframe(
            pd.DataFrame(class_stats),
            use_container_width=True,
            hide_index=True
        )

    st.write("")
    section("ПОСЛЕДНИ ОЦЕНКИ")

    if not grades.empty:
        st.dataframe(
            grades.head(8),
            use_container_width=True,
            hide_index=True
        )


# =========================================================
# STUDENTS
# =========================================================

def page_students():
    hero("Ученици", "Добавяй, разглеждай и управлявай учениците.", "👥")

    tab1, tab2, tab3 = st.tabs(["Всички ученици", "Добави ученик", "Профил на ученик"])

    with tab1:
        students = get_students()
        stats = get_grade_statistics()

        display = students.merge(
            stats[["id", "average_grade", "grade_count"]],
            on="id",
            how="left"
        )

        display["Ученик"] = display["first_name"] + " " + display["last_name"]
        display = display.rename(columns={
            "class_name": "Клас",
            "email": "Имейл",
            "average_grade": "Среден успех",
            "grade_count": "Брой оценки"
        })

        st.dataframe(
            display[["id", "Ученик", "Клас", "Имейл", "Среден успех", "Брой оценки"]],
            use_container_width=True,
            hide_index=True
        )

        st.caption("Изтриването на ученик премахва и неговите оценки, домашни и присъствия.")

        options = student_options()
        if options:
            selected = st.selectbox("Избери ученик за изтриване", list(options.keys()))
            if st.button("🗑️ Изтрий избрания ученик", type="secondary"):
                execute("DELETE FROM students WHERE id = ?", (options[selected],))
                st.success("Ученикът е изтрит.")
                st.rerun()

    with tab2:
        with st.form("add_student_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            first = col1.text_input("Име")
            last = col2.text_input("Фамилия")
            class_name = st.selectbox("Клас", ["8А", "8Б", "9А", "9Б", "10А", "10Б", "11А", "12А"])
            email = st.text_input("Имейл (по желание)")

            submitted = st.form_submit_button("Добави ученик")

            if submitted:
                if not first.strip() or not last.strip():
                    st.error("Въведи име и фамилия.")
                else:
                    execute("""
                        INSERT INTO students
                        (first_name, last_name, class_name, email, created_at)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        first.strip(), last.strip(), class_name,
                        email.strip(), date.today().isoformat()
                    ))
                    st.success("Ученикът е добавен успешно.")
                    st.rerun()

    with tab3:
        options = student_options()
        if not options:
            show_empty("Няма ученици.")
        else:
            selected = st.selectbox("Избери ученик", list(options.keys()), key="profile_student")
            student_id = options[selected]

            student_grades = query_df("""
                SELECT subject AS Предмет, grade AS Оценка,
                       grade_type AS Вид, description AS Описание,
                       grade_date AS Дата
                FROM grades
                WHERE student_id = ?
                ORDER BY grade_date DESC
            """, (student_id,))

            student_attendance = query_df("""
                SELECT attendance_date AS Дата, status AS Статус, note AS Бележка
                FROM attendance
                WHERE student_id = ?
                ORDER BY attendance_date DESC
            """, (student_id,))

            avg = student_grades["Оценка"].mean() if not student_grades.empty else 0

            a, b, c = st.columns(3)
            a.metric("Среден успех", f"{avg:.2f}" if avg else "—")
            b.metric("Брой оценки", len(student_grades))
            c.metric(
                "Отсъствия",
                int((student_attendance["Статус"] == "Отсъствал").sum())
                if not student_attendance.empty else 0
            )

            st.subheader("Оценки")
            st.dataframe(student_grades, use_container_width=True, hide_index=True)

            st.subheader("Присъствия")
            st.dataframe(student_attendance, use_container_width=True, hide_index=True)


# =========================================================
# GRADES
# =========================================================

def page_grades():
    hero("Оценки", "Въвеждай оценки и следи успеха по предмети.", "📊")

    tab1, tab2, tab3 = st.tabs(["Добави оценка", "Всички оценки", "Анализ"])

    with tab1:
        options = student_options()

        if not options:
            show_empty("Първо добави ученик.")
        else:
            with st.form("add_grade_form", clear_on_submit=True):
                selected = st.selectbox("Ученик", list(options.keys()))
                subject = st.selectbox(
                    "Предмет",
                    ["Математика", "Български език", "Английски език",
                     "История", "Биология", "География", "Физика",
                     "Химия", "Информатика", "Друг"]
                )
                grade = st.number_input("Оценка", min_value=2.0, max_value=6.0, value=5.0, step=0.25)
                grade_type = st.selectbox(
                    "Вид оценка",
                    ["Контролно", "Класна работа", "Домашна работа",
                     "Устно изпитване", "Тест", "Проект", "Друго"]
                )
                description = st.text_input("Описание")
                grade_date = st.date_input("Дата", value=date.today())

                submitted = st.form_submit_button("Запази оценката")

                if submitted:
                    execute("""
                        INSERT INTO grades
                        (student_id, subject, grade, grade_type, description, grade_date)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        options[selected], subject, grade,
                        grade_type, description, grade_date.isoformat()
                    ))
                    st.success("Оценката е записана.")
                    st.rerun()

    with tab2:
        grades = get_all_grades()

        if grades.empty:
            show_empty("Няма оценки.")
        else:
            st.dataframe(grades, use_container_width=True, hide_index=True)

            grade_ids = query_df("""
                SELECT g.id, s.first_name || ' ' || s.last_name AS student,
                       g.subject, g.grade, g.grade_date
                FROM grades g JOIN students s ON s.id = g.student_id
                ORDER BY g.id DESC
            """)

            selected_id = st.selectbox(
                "Избери оценка за изтриване",
                grade_ids["id"].tolist(),
                format_func=lambda x: (
                    f"#{x} — {grade_ids[grade_ids['id'] == x].iloc[0]['student']} | "
                    f"{grade_ids[grade_ids['id'] == x].iloc[0]['subject']} | "
                    f"{grade_ids[grade_ids['id'] == x].iloc[0]['grade']}"
                )
            )

            if st.button("Изтрий избраната оценка"):
                execute("DELETE FROM grades WHERE id = ?", (selected_id,))
                st.success("Оценката е изтрита.")
                st.rerun()

    with tab3:
        grades = get_all_grades()
        if grades.empty:
            show_empty("Няма оценки за анализ.")
        else:
            subject = grades.groupby("subject", as_index=False).agg(
                Среден_успех=("grade", "mean"),
                Брой_оценки=("grade", "count")
            )
            subject["Среден_успех"] = subject["Среден_успех"].round(2)

            fig = px.bar(
                subject,
                x="subject",
                y="Среден_успех",
                color="Среден_успех",
                text="Среден_успех",
                color_continuous_scale=["#e87979", "#e5bd68", "#4ed6a3"]
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#dce0f5",
                yaxis=dict(range=[0, 6.5], gridcolor="#292f48"),
                coloraxis_showscale=False
            )
            st.plotly_chart(fig, use_container_width=True)

            st.dataframe(subject, use_container_width=True, hide_index=True)


# =========================================================
# HOMEWORK
# =========================================================

def page_homework():
    hero("Домашни работи", "Задавай задачи и следи кой ги е предал.", "📝")

    tab1, tab2, tab3 = st.tabs(["Всички домашни", "Добави домашно", "Предавания"])

    with tab1:
        homework = get_homework_overview()

        if homework.empty:
            show_empty("Няма добавени домашни.")
        else:
            display = homework.rename(columns={
                "title": "Заглавие",
                "subject": "Предмет",
                "class_name": "Клас",
                "assigned_date": "Зададено на",
                "due_date": "Краен срок",
                "total_students": "Ученици",
                "submitted": "Предадени",
                "late": "Закъснели",
                "missing": "Непредадени"
            })
            st.dataframe(
                display[[
                    "id", "Заглавие", "Предмет", "Клас", "Зададено на",
                    "Краен срок", "Ученици", "Предадени", "Закъснели", "Непредадени"
                ]],
                use_container_width=True,
                hide_index=True
            )

            selected_id = st.selectbox("Домашно за изтриване", homework["id"].tolist())
            if st.button("Изтрий избраното домашно"):
                execute("DELETE FROM homework WHERE id = ?", (selected_id,))
                st.success("Домашното е изтрито.")
                st.rerun()

    with tab2:
        with st.form("add_homework_form", clear_on_submit=True):
            title = st.text_input("Заглавие на домашното")
            subject = st.selectbox(
                "Предмет",
                ["Математика", "Български език", "Английски език",
                 "История", "Биология", "География", "Физика", "Химия", "Информатика"]
            )
            class_name = st.selectbox("Клас", class_options() or ["8А", "8Б"])
            description = st.text_area("Описание и инструкции")
            assigned = st.date_input("Дата на задаване", value=date.today())
            due = st.date_input("Краен срок", value=date.today() + timedelta(days=7))

            submitted = st.form_submit_button("Създай домашно")

            if submitted:
                if not title.strip():
                    st.error("Въведи заглавие.")
                elif due < assigned:
                    st.error("Крайният срок не може да е преди датата на задаване.")
                else:
                    homework_id = execute("""
                        INSERT INTO homework
                        (title, subject, class_name, description, assigned_date, due_date)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        title.strip(), subject, class_name, description,
                        assigned.isoformat(), due.isoformat()
                    ))

                    students = query_df(
                        "SELECT id FROM students WHERE class_name = ?",
                        (class_name,)
                    )

                    for student_id in students["id"].tolist():
                        execute("""
                            INSERT OR IGNORE INTO submissions
                            (homework_id, student_id, status)
                            VALUES (?, ?, 'Не е предадено')
                        """, (homework_id, student_id))

                    st.success("Домашното е създадено и е добавено към учениците от класа.")
                    st.rerun()

    with tab3:
        homework = query_df("""
            SELECT id, title, class_name FROM homework ORDER BY due_date DESC
        """)

        if homework.empty:
            show_empty("Няма домашни.")
        else:
            homework_id = st.selectbox(
                "Избери домашно",
                homework["id"].tolist(),
                format_func=lambda x: (
                    f"{homework[homework['id'] == x].iloc[0]['title']} "
                    f"({homework[homework['id'] == x].iloc[0]['class_name']})"
                )
            )

            submissions = query_df("""
                SELECT
                    sub.id,
                    s.first_name || ' ' || s.last_name AS Ученик,
                    s.class_name AS Клас,
                    sub.status AS Статус,
                    sub.score AS Оценка,
                    sub.feedback AS Коментар
                FROM submissions sub
                JOIN students s ON s.id = sub.student_id
                WHERE sub.homework_id = ?
                ORDER BY s.last_name
            """, (homework_id,))

            if submissions.empty:
                st.info("Няма ученици към това домашно.")
            else:
                st.dataframe(submissions, use_container_width=True, hide_index=True)

                submission_id = st.selectbox(
                    "Избери предаване за редакция",
                    submissions["id"].tolist(),
                    format_func=lambda x: (
                        f"{submissions[submissions['id'] == x].iloc[0]['Ученик']} "
                        f"— {submissions[submissions['id'] == x].iloc[0]['Статус']}"
                    )
                )

                current = submissions[submissions["id"] == submission_id].iloc[0]

                with st.form("edit_submission_form"):
                    status = st.selectbox(
                        "Статус",
                        ["Не е предадено", "Предадено", "Закъсняло"],
                        index=[
                            "Не е предадено", "Предадено", "Закъсняло"
                        ].index(current["Статус"])
                    )
                    score = st.number_input(
                        "Оценка (0 означава без оценка)",
                        min_value=0.0, max_value=6.0,
                        value=float(current["Оценка"]) if pd.notna(current["Оценка"]) else 0.0,
                        step=0.25
                    )
                    feedback = st.text_area(
                        "Коментар",
                        value=current["Коментар"] if pd.notna(current["Коментар"]) else ""
                    )

                    save = st.form_submit_button("Запази промените")

                    if save:
                        submitted_date = date.today().isoformat() if status != "Не е предадено" else None
                        execute("""
                            UPDATE submissions
                            SET status = ?, score = ?, feedback = ?, submitted_date = ?
                            WHERE id = ?
                        """, (
                            status,
                            score if score > 0 else None,
                            feedback,
                            submitted_date,
                            submission_id
                        ))
                        st.success("Информацията е обновена.")
                        st.rerun()


# =========================================================
# ATTENDANCE
# =========================================================

def page_attendance():
    hero("Присъствия", "Отбелязвай присъствия, отсъствия и закъснения.", "📅")

    tab1, tab2 = st.tabs(["Отбележи присъствие", "Справка"])

    with tab1:
        options = student_options()

        with st.form("attendance_form"):
            selected = st.selectbox("Ученик", list(options.keys()))
            attendance_date = st.date_input("Дата", value=date.today())
            status = st.selectbox(
                "Статус",
                ["Присъствал", "Отсъствал", "Закъснял"]
            )
            note = st.text_input("Бележка (по желание)")
            submitted = st.form_submit_button("Запази присъствието")

            if submitted:
                student_id = options[selected]
                existing = query_df("""
                    SELECT id FROM attendance
                    WHERE student_id = ? AND attendance_date = ?
                """, (student_id, attendance_date.isoformat()))

                if not existing.empty:
                    execute("""
                        UPDATE attendance
                        SET status = ?, note = ?
                        WHERE id = ?
                    """, (status, note, int(existing.iloc[0]["id"])))
                else:
                    execute("""
                        INSERT INTO attendance
                        (student_id, attendance_date, status, note)
                        VALUES (?, ?, ?, ?)
                    """, (student_id, attendance_date.isoformat(), status, note))

                st.success("Присъствието е записано.")
                st.rerun()

    with tab2:
        attendance = query_df("""
            SELECT
                s.first_name || ' ' || s.last_name AS Ученик,
                s.class_name AS Клас,
                COUNT(CASE WHEN a.status = 'Присъствал' THEN 1 END) AS Присъствия,
                COUNT(CASE WHEN a.status = 'Отсъствал' THEN 1 END) AS Отсъствия,
                COUNT(CASE WHEN a.status = 'Закъснял' THEN 1 END) AS Закъснения
            FROM students s
            LEFT JOIN attendance a ON s.id = a.student_id
            GROUP BY s.id
            ORDER BY Отсъствия DESC
        """)

        st.dataframe(attendance, use_container_width=True, hide_index=True)

        if not attendance.empty:
            fig = px.bar(
                attendance,
                x="Ученик",
                y=["Присъствия", "Отсъствия", "Закъснения"],
                barmode="group",
                color_discrete_sequence=["#4ed6a3", "#e87979", "#e5bd68"]
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#dce0f5",
                xaxis=dict(gridcolor="#292f48"),
                yaxis=dict(gridcolor="#292f48")
            )
            st.plotly_chart(fig, use_container_width=True)


# =========================================================
# ANALYTICS
# =========================================================

def page_analytics():
    hero("Анализи и статистика", "По-задълбочен поглед върху представянето на класовете.", "📈")

    students = get_students()
    grades = get_all_grades()
    stats = get_grade_statistics()

    if grades.empty:
        show_empty("Добави оценки, за да видиш анализите.")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Среден успех", f"{grades['grade'].mean():.2f}")
    c2.metric("Най-висока оценка", f"{grades['grade'].max():.2f}")
    c3.metric("Най-ниска оценка", f"{grades['grade'].min():.2f}")

    section("РАЗПРЕДЕЛЕНИЕ НА ОЦЕНКИТЕ")
    fig = px.histogram(
        grades,
        x="grade",
        nbins=17,
        color_discrete_sequence=["#8276f5"],
        labels={"grade": "Оценка", "count": "Брой"}
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dce0f5",
        xaxis=dict(gridcolor="#292f48"),
        yaxis=dict(gridcolor="#292f48")
    )
    st.plotly_chart(fig, use_container_width=True)

    section("СРЕДЕН УСПЕХ ПО КЛАС")
    class_data = []
    for class_name, group in students.groupby("class_name"):
        ids = group["id"].tolist()
        placeholders = ",".join(["?"] * len(ids))
        result = query_df(
            f"SELECT AVG(grade) AS avg FROM grades WHERE student_id IN ({placeholders})",
            tuple(ids)
        )
        class_data.append({
            "Клас": class_name,
            "Среден успех": round(result.iloc[0]["avg"] or 0, 2)
        })

    class_df = pd.DataFrame(class_data)
    fig = px.bar(
        class_df,
        x="Клас",
        y="Среден успех",
        text="Среден успех",
        color="Среден успех",
        color_continuous_scale=["#e87979", "#e5bd68", "#4ed6a3"]
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#dce0f5",
        yaxis=dict(range=[0, 6.5], gridcolor="#292f48"),
        coloraxis_showscale=False
    )
    st.plotly_chart(fig, use_container_width=True)

    section("ПОДРОБНО КЛАСИРАНЕ")
    ranking = stats.dropna(subset=["average_grade"]).copy()
    ranking["Ученик"] = ranking["first_name"] + " " + ranking["last_name"]
    ranking = ranking.sort_values("average_grade", ascending=False)

    st.dataframe(
        ranking[["Ученик", "class_name", "average_grade", "grade_count", "highest_grade", "lowest_grade"]].rename(
            columns={
                "class_name": "Клас",
                "average_grade": "Среден успех",
                "grade_count": "Брой оценки",
                "highest_grade": "Най-висока",
                "lowest_grade": "Най-ниска"
            }
        ),
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# CHATBOT PAGE
# =========================================================

def page_chatbot():
    hero(
        "ClassroomOS Assistant",
        "Попитай за ученици, оценки, домашни и присъствия.",
        "🤖"
    )

    st.markdown("""
    <div class="chat-hint">
        💡 Можеш да задаваш въпроси на български. Чатботът анализира реалните данни,
        записани в ClassroomOS.
    </div>
    """, unsafe_allow_html=True)

    examples = [
        "Кой е най-добрият ученик?",
        "Какъв е общият среден успех?",
        "Кои ученици имат най-ниски оценки?",
        "Какви домашни не са предадени?",
        "Кой има най-много отсъствия?"
    ]

    cols = st.columns(len(examples))
    for col, example in zip(cols, examples):
        with col:
            if st.button(example, key="chat_" + str(examples.index(example))):
                st.session_state.chat_messages.append({
                    "role": "user",
                    "content": example
                })
                st.session_state.chat_messages.append({
                    "role": "assistant",
                    "content": chatbot_answer(example)
                })
                st.rerun()

    st.divider()

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [{
            "role": "assistant",
            "content": (
                "Здравей! 👋 Аз съм ClassroomOS Assistant.\n\n"
                "Мога да ти помогна да анализираш успеха на учениците, "
                "да намираш липсващи домашни и да проверяваш присъствията.\n\n"
                "Какво искаш да проверим?"
            )
        }]

    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Напиши въпрос за твоя клас...")

    if question:
        st.session_state.chat_messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        answer = chatbot_answer(question)

        st.session_state.chat_messages.append({
            "role": "assistant",
            "content": answer
        })

        with st.chat_message("assistant"):
            st.markdown(answer)

    if st.button("🧹 Изчисти разговора"):
        st.session_state.chat_messages = []
        st.rerun()


# =========================================================
# REPORTS & EXPORT
# =========================================================

def page_reports():
    hero("Отчети и експортиране", "Изтегляй справки за ученици, оценки и домашни.", "📄")

    students = get_students()
    grades = get_all_grades()
    stats = get_grade_statistics()
    homework = get_homework_overview()

    st.subheader("Експорт на данни")

    if not students.empty:
        st.download_button(
            "⬇️ Изтегли учениците (CSV)",
            students.to_csv(index=False).encode("utf-8-sig"),
            "students.csv",
            "text/csv"
        )

    if not grades.empty:
        st.download_button(
            "⬇️ Изтегли оценките (CSV)",
            grades.to_csv(index=False).encode("utf-8-sig"),
            "grades.csv",
            "text/csv"
        )

    if not stats.empty:
        st.download_button(
            "⬇️ Изтегли класирането (CSV)",
            stats.to_csv(index=False).encode("utf-8-sig"),
            "student_ranking.csv",
            "text/csv"
        )

    if not homework.empty:
        st.download_button(
            "⬇️ Изтегли домашните (CSV)",
            homework.to_csv(index=False).encode("utf-8-sig"),
            "homework.csv",
            "text/csv"
        )

    st.divider()
    st.subheader("Обобщен отчет")

    if not grades.empty:
        report = stats.copy()
        report["Ученик"] = report["first_name"] + " " + report["last_name"]
        report = report[[
            "Ученик", "class_name", "average_grade", "grade_count",
            "highest_grade", "lowest_grade"
        ]].rename(columns={
            "class_name": "Клас",
            "average_grade": "Среден успех",
            "grade_count": "Брой оценки",
            "highest_grade": "Най-висока оценка",
            "lowest_grade": "Най-ниска оценка"
        })

        st.dataframe(report, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Архив на базата данни")

    st.caption(
        "Можеш да направиш копие на базата данни. То съдържа учениците, оценките, "
        "домашните и присъствията."
    )

    try:
        with open(DB_FILE, "rb") as file:
            st.download_button(
                "💾 Изтегли резервно копие",
                file.read(),
                "classroomos_backup.db",
                "application/octet-stream"
            )
    except FileNotFoundError:
        st.warning("Базата данни все още не е създадена.")


# =========================================================
# SETTINGS
# =========================================================

def page_settings():
    hero("Настройки", "Информация за приложението и управление на примерните данни.", "⚙️")

    st.subheader("Информация")
    st.write("**Приложение:** ClassroomOS V2")
    st.write("**Версия:** 2.0")
    st.write("**База данни:** SQLite")
    st.write("**Чат интерфейс:** Streamlit Chat")
    st.write("**AI API:** Не се използва")
    st.write("**Локален AI модел:** Не се използва")

    st.divider()

    st.subheader("Данни")
    st.write("Примерните ученици и оценки се добавят автоматично само когато базата данни е празна.")

    if st.button("🔄 Зареди примерни данни, ако базата е празна"):
        seed_demo_data()
        st.success("Проверката приключи. Ако базата е била празна, примерните данни са добавени.")
        st.rerun()

    st.warning(
        "Бутонът по-долу изтрива всички данни от тази база данни. "
        "Направи резервно копие, ако искаш да ги запазиш."
    )

    if "confirm_reset" not in st.session_state:
        st.session_state.confirm_reset = False

    if st.button("🗑️ Изтрий всички данни"):
        st.session_state.confirm_reset = True

    if st.session_state.confirm_reset:
        st.error("Сигурен ли си? Това действие не може да бъде отменено.")
        col1, col2 = st.columns(2)

        with col1:
            if st.button("Да, изтрий всичко"):
                with get_connection() as conn:
                    conn.execute("DELETE FROM submissions")
                    conn.execute("DELETE FROM attendance")
                    conn.execute("DELETE FROM grades")
                    conn.execute("DELETE FROM homework")
                    conn.execute("DELETE FROM students")

                st.session_state.confirm_reset = False
                st.session_state.chat_messages = []
                st.success("Всички данни са изтрити.")
                st.rerun()

        with col2:
            if st.button("Отказ"):
                st.session_state.confirm_reset = False
                st.rerun()


# =========================================================
# APP START
# =========================================================

def main():
    init_database()
    seed_demo_data()

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    with st.sidebar:
        st.markdown("""
        <div style="padding: 10px 5px 22px 5px;">
            <div style="font-size: 27px; font-weight: 800; color: white;">
                🎓 Classroom<span style="color:#8e83ff;">OS</span>
            </div>
            <div style="font-size: 11px; color: #8992b5; letter-spacing: 2px;">
                TEACHER MANAGEMENT SYSTEM
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        pages = {
            "🏠  Табло": page_dashboard,
            "👥  Ученици": page_students,
            "📊  Оценки": page_grades,
            "📝  Домашни": page_homework,
            "📅  Присъствия": page_attendance,
            "📈  Анализи": page_analytics,
            "🤖  Чатбот": page_chatbot,
            "📄  Отчети": page_reports,
            "⚙️  Настройки": page_settings
        }

        selected_page = st.radio(
            "НАВИГАЦИЯ",
            list(pages.keys()),
            label_visibility="collapsed"
        )

        st.markdown("---")

        students_count = len(get_students())
        grades_count = len(get_all_grades())

        st.markdown(
            f"""
            <div style="background:#191e31; border:1px solid #303752;
                        border-radius:13px; padding:14px;">
                <div style="font-size:11px; color:#929ab9; letter-spacing:1px;">
                    DATABASE STATUS
                </div>
                <div style="color:#55d6a5; font-weight:700; margin-top:5px;">
                    ● Connected
                </div>
                <div style="font-size:12px; color:#aeb5d2; margin-top:8px;">
                    {students_count} ученици<br>
                    {grades_count} оценки
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown(
            "<div style='color:#626b8e; font-size:11px; text-align:center; margin-top:25px;'>"
            "CLASSROOMOS V2.0<br>Made for teachers"
            "</div>",
            unsafe_allow_html=True
        )

    pages[selected_page]()


if __name__ == "__main__":
    main()
