import os
import sqlite3
import json
import re
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "teacher_dashboard.db")

st.set_page_config(
    page_title="ClassroomOS | Teacher Workspace",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- Styling --------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0b1020; color: #eef2ff; }
[data-testid="stSidebar"] { background: linear-gradient(180deg,#111a31 0%,#101629 100%); border-right: 1px solid #25304a; }
[data-testid="stHeader"] { background: rgba(11,16,32,.85); }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1500px; }
h1,h2,h3 { font-family: 'Manrope', sans-serif !important; letter-spacing: -.035em; }
.hero { background: linear-gradient(120deg,#202c52 0%,#252052 55%,#3b2465 100%); border:1px solid #42416f; border-radius:22px; padding:25px 28px; margin-bottom:22px; }
.hero-kicker { color:#b9c3ff; font-size:12px; font-weight:700; letter-spacing:.13em; text-transform:uppercase; }
.hero-title { font-family:Manrope,sans-serif; font-size:31px; font-weight:800; margin:5px 0 4px; color:#fff; }
.hero-sub { color:#c8d0ef; font-size:14px; }
.metric-card { background:linear-gradient(145deg,#17223b,#141b30); border:1px solid #2b3857; border-radius:17px; padding:17px 18px; min-height:115px; }
.metric-label { color:#9eaccb; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:.07em; }
.metric-value { color:#f6f7ff; font-family:Manrope,sans-serif; font-size:29px; font-weight:800; margin-top:5px; }
.metric-foot { color:#8d9bb9; font-size:12px; margin-top:3px; }
.panel { background:#131c31; border:1px solid #293653; border-radius:18px; padding:18px 20px; }
.small-muted { color:#9aa8c6; font-size:13px; }
.pill { display:inline-block; padding:5px 10px; border-radius:30px; background:#26345b; color:#c9d4ff; font-size:11px; font-weight:700; }
div[data-testid="stMetric"] { background:#17223b; border:1px solid #2b3857; padding:14px 16px; border-radius:15px; }
div[data-testid="stMetricLabel"] { color:#aab7d4; }
div[data-testid="stMetricValue"] { color:#f4f6ff; }
.stButton > button { border-radius:10px; font-weight:700; border:1px solid #4756a0; }
.stButton > button[kind="primary"] { background:linear-gradient(100deg,#6657e8,#8a5cf6); border:0; }
div[data-baseweb="input"] input, div[data-baseweb="textarea"] textarea { background:#10192d; }
[data-testid="stDataFrame"] { border:1px solid #293653; border-radius:12px; overflow:hidden; }
hr { border-color:#293653; }
</style>
""", unsafe_allow_html=True)

# ----------------------------- Database -------------------------------------
def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS students(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class_name TEXT DEFAULT 'Class 7A',
            email TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS grades(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            grade REAL NOT NULL,
            max_grade REAL DEFAULT 6,
            grade_type TEXT DEFAULT 'Test',
            grade_date TEXT NOT NULL,
            comment TEXT DEFAULT '',
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS homework(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT DEFAULT '',
            description TEXT DEFAULT '',
            assigned_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            max_points REAL DEFAULT 100
        );
        CREATE TABLE IF NOT EXISTS homework_status(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            homework_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            status TEXT DEFAULT 'Not submitted',
            score REAL,
            feedback TEXT DEFAULT '',
            UNIQUE(homework_id, student_id),
            FOREIGN KEY(homework_id) REFERENCES homework(id) ON DELETE CASCADE,
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS attendance(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL,
            note TEXT DEFAULT '',
            UNIQUE(student_id, attendance_date),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS announcements(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            body TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        count = c.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if count == 0:
            demo = [
                ("Maria Ivanova","Class 7A","maria@example.com","Consistent and active."),
                ("Georgi Petrov","Class 7A","georgi@example.com","Strong in mathematics."),
                ("Elena Dimitrova","Class 7A","elena@example.com","Excellent written work."),
                ("Nikolay Georgiev","Class 7A","nikolay@example.com","Benefits from extra practice."),
                ("Viktoria Stoyanova","Class 7A","viktoria@example.com","Very creative."),
                ("Daniel Hristov","Class 7A","daniel@example.com","Good class participation."),
                ("Sofia Koleva","Class 7A","sofia@example.com",""),
                ("Martin Angelov","Class 7A","martin@example.com","Needs support with deadlines."),
            ]
            c.executemany("INSERT INTO students(name,class_name,email,notes) VALUES(?,?,?,?)", demo)
            ids = [r[0] for r in c.execute("SELECT id FROM students").fetchall()]
            subjects = ["Mathematics","Bulgarian","English","History","Biology"]
            sample_grades = [
                [6,5.75,6,5.5],[5,5.5,4.5,5],[6,6,5.75,6],[3.5,4,4.5,3],
                [5.5,6,5,5.75],[4.5,5,5.5,4],[5.75,5.5,6,5],[3,4,3.5,4.5]
            ]
            for sid, vals in zip(ids, sample_grades):
                for i, val in enumerate(vals):
                    c.execute("""INSERT INTO grades(student_id,subject,grade,max_grade,grade_type,grade_date)
                                 VALUES(?,?,?,?,?,?)""",
                              (sid, subjects[i % len(subjects)], val, 6, "Test",
                               (date.today()-timedelta(days=28-i*5)).isoformat()))
            c.execute("""INSERT INTO homework(title,subject,description,assigned_date,due_date,max_points)
                         VALUES(?,?,?,?,?,?)""",
                      ("Fractions practice","Mathematics","Complete exercises 1–12 in your workbook.",
                       date.today().isoformat(),(date.today()+timedelta(days=3)).isoformat(),100))
            c.execute("""INSERT INTO homework(title,subject,description,assigned_date,due_date,max_points)
                         VALUES(?,?,?,?,?,?)""",
                      ("Essay: My favourite book","Bulgarian","Write 250–300 words.",
                       (date.today()-timedelta(days=5)).isoformat(),(date.today()-timedelta(days=1)).isoformat(),100))
            hids = [r[0] for r in c.execute("SELECT id FROM homework").fetchall()]
            for i, sid in enumerate(ids):
                c.execute("INSERT OR IGNORE INTO homework_status(homework_id,student_id,status,score) VALUES(?,?,?,?)",
                          (hids[0],sid,"Submitted" if i%3 else "In progress", 80+i*2 if i%3 else None))
                c.execute("INSERT OR IGNORE INTO homework_status(homework_id,student_id,status,score) VALUES(?,?,?,?)",
                          (hids[1],sid,"Submitted" if i not in (3,7) else "Not submitted", 75+i*3 if i not in (3,7) else None))
            for sid in ids:
                c.execute("INSERT OR IGNORE INTO attendance(student_id,attendance_date,status) VALUES(?,?,?)",
                          (sid,(date.today()-timedelta(days=1)).isoformat(),"Present"))
            c.execute("INSERT INTO announcements(title,body) VALUES(?,?)",
                      ("Welcome to ClassroomOS","Your teacher workspace is ready. Replace the sample class with your own students."))
    # Enable FK enforcement for new connections in this app session
    with db() as c:
        c.execute("PRAGMA foreign_keys=ON")

init_db()

# ----------------------------- Data helpers ---------------------------------
def read_df(query, params=()):
    with db() as c:
        return pd.read_sql_query(query, c, params=params)

def run_sql(query, params=()):
    with db() as c:
        c.execute("PRAGMA foreign_keys=ON")
        cur = c.execute(query, params)
        c.commit()
        return cur.lastrowid

def students_df():
    return read_df("SELECT * FROM students ORDER BY name")

def grade_df():
    return read_df("""SELECT g.*,s.name AS student_name,s.class_name FROM grades g
                      JOIN students s ON s.id=g.student_id ORDER BY g.grade_date DESC""")

def averages_df():
    return read_df("""SELECT s.id,s.name,s.class_name,COUNT(g.id) AS grade_count,
                      ROUND(AVG(g.grade),2) AS average, MIN(g.grade) AS lowest, MAX(g.grade) AS highest
                      FROM students s LEFT JOIN grades g ON s.id=g.student_id
                      GROUP BY s.id ORDER BY average DESC""")

def grade_to_percent(row):
    return (float(row["grade"]) / float(row["max_grade"])) * 100 if row["max_grade"] else 0

def fmt_grade(value):
    return "—" if pd.isna(value) else f"{value:.2f}".rstrip("0").rstrip(".")

def metric(label, value, foot="", icon=""):
    st.markdown(f"""<div class="metric-card"><div class="metric-label">{icon} {label}</div>
    <div class="metric-value">{value}</div><div class="metric-foot">{foot}</div></div>""", unsafe_allow_html=True)

def page_header(kicker, title, subtitle):
    st.markdown(f"""<div class="hero"><div class="hero-kicker">{kicker}</div>
    <div class="hero-title">{title}</div><div class="hero-sub">{subtitle}</div></div>""", unsafe_allow_html=True)

# ----------------------------- Sidebar --------------------------------------
with st.sidebar:
    st.markdown("## 🎓 ClassroomOS")
    st.caption("TEACHER WORKSPACE")
    st.markdown("---")
    page = st.radio("WORKSPACE", [
        "Overview", "Students", "Gradebook", "Homework", "Attendance",
        "Analytics", "AI Teacher", "Reports & Export", "Settings"
    ], label_visibility="visible")
    st.markdown("---")
    class_list = students_df()["class_name"].dropna().unique().tolist()
    if not class_list:
        class_list = ["Class 7A"]
    selected_class = st.selectbox("Active class", class_list)
    st.markdown("<div class='small-muted'>LOCAL MODE · Data is stored on this computer</div>", unsafe_allow_html=True)

students = students_df()
class_students = students[students["class_name"] == selected_class]
class_ids = class_students["id"].tolist()
all_grades = grade_df()
grades = all_grades[all_grades["student_id"].isin(class_ids)] if not all_grades.empty else all_grades
averages = averages_df()
class_averages = averages[averages["id"].isin(class_ids)] if not averages.empty else averages
homeworks = read_df("SELECT * FROM homework ORDER BY due_date DESC")
attendance = read_df("""SELECT a.*,s.name AS student_name,s.class_name FROM attendance a
                        JOIN students s ON s.id=a.student_id ORDER BY attendance_date DESC""")
today = date.today()

# ----------------------------- Overview -------------------------------------
if page == "Overview":
    page_header("YOUR CLASS AT A GLANCE", "Good morning, teacher. 👋",
                f"Here’s what’s happening in {selected_class}. Your classroom, organised in one place.")
    n_students = len(class_students)
    avg = class_grades_avg = grades["grade"].mean() if not grades.empty else 0
    best = class_averages.dropna(subset=["average"]).head(1) if not class_averages.empty else pd.DataFrame()
    pending = read_df("""SELECT COUNT(*) AS n FROM homework_status hs JOIN homework h ON h.id=hs.homework_id
                         JOIN students s ON s.id=hs.student_id WHERE s.class_name=? AND hs.status!='Submitted'""",
                      (selected_class,)).iloc[0]["n"]
    present_today = attendance[(attendance["attendance_date"] == today.isoformat()) &
                               (attendance["class_name"] == selected_class) &
                               (attendance["status"] == "Present")]["student_id"].nunique() if not attendance.empty else 0
    c1,c2,c3,c4 = st.columns(4)
    with c1: metric("Students", n_students, "In the selected class", "👥")
    with c2: metric("Class average", f"{avg:.2f}" if not pd.isna(avg) else "—", "Arithmetic mean of all grades", "📊")
    with c3: metric("Homework to review", int(pending), "Not submitted or in progress", "📝")
    with c4: metric("Present today", f"{present_today}/{n_students}", "Attendance marked for today", "✅")
    st.write("")
    left,right = st.columns([1.45,1])
    with left:
        st.markdown("### 📈 Grade distribution")
        if not grades.empty:
            hist = px.histogram(grades, x="grade", nbins=12, color_discrete_sequence=["#8b7cff"],
                                labels={"grade":"Grade","count":"Number of grades"})
            hist.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                               margin=dict(l=5,r=5,t=10,b=5),height=300)
            st.plotly_chart(hist,use_container_width=True,config={"displayModeBar":False})
        else: st.info("Add grades to see your class distribution.")
    with right:
        st.markdown("### 🏆 Class leaders")
        leaders = class_averages.dropna(subset=["average"]).head(5)
        if not leaders.empty:
            for i, r in enumerate(leaders.itertuples(),1):
                st.markdown(f"""<div class="panel" style="padding:11px 14px;margin-bottom:8px">
                <b>{['🥇','🥈','🥉','4.','5.'][i-1]} {r.name}</b>
                <span style="float:right;color:#c4b5fd;font-weight:800">{r.average:.2f} / 6</span>
                <div class="small-muted">{r.grade_count} recorded grades</div></div>""",unsafe_allow_html=True)
        else: st.info("No grades yet.")
    st.markdown("### ⏰ Upcoming homework")
    upcoming = homeworks[homeworks["due_date"] >= today.isoformat()].sort_values("due_date").head(4)
    if upcoming.empty: st.info("No upcoming deadlines. Enjoy the breathing room!")
    else:
        for r in upcoming.itertuples():
            days = (date.fromisoformat(r.due_date)-today).days
            label = "Due today" if days==0 else f"Due in {days} days"
            st.markdown(f"""<div class="panel" style="margin-bottom:8px;padding:12px 16px">
            <b>{r.title}</b> <span class="pill">{r.subject or 'General'}</span>
            <span style="float:right;color:#c4b5fd">{label}</span><div class="small-muted">{r.due_date}</div></div>""",unsafe_allow_html=True)

# ----------------------------- Students -------------------------------------
elif page == "Students":
    page_header("PEOPLE & PROFILES","Students","Manage your class roster and get a quick view of every learner.")
    tab1,tab2,tab3 = st.tabs(["Student directory","Add student","Import CSV"])
    with tab1:
        q = st.text_input("Search students",placeholder="Search by name or email...")
        view = class_students.copy()
        if q: view = view[view["name"].str.contains(q,case=False,na=False) | view["email"].str.contains(q,case=False,na=False)]
        joined = class_averages[["id","average","grade_count"]] if not class_averages.empty else pd.DataFrame(columns=["id","average","grade_count"])
        view = view.merge(joined,on="id",how="left")
        st.dataframe(view[["name","class_name","email","average","grade_count","notes"]].rename(
            columns={"name":"Student","class_name":"Class","email":"Email","average":"Average / 6","grade_count":"Grades","notes":"Teacher notes"}),
            use_container_width=True,hide_index=True)
        st.markdown("#### Student profile")
        if not class_students.empty:
            chosen = st.selectbox("Choose a student",class_students["name"].tolist(),key="profile_student")
            sr = class_students[class_students["name"]==chosen].iloc[0]
            sc1,sc2 = st.columns(2)
            with sc1:
                st.markdown(f"**{sr['name']}**")
                st.caption(f"{sr['class_name']} · {sr['email'] or 'No email'}")
                st.write(sr["notes"] or "No teacher notes.")
            with sc2:
                prof_grades = all_grades[all_grades["student_id"]==sr["id"]]
                if not prof_grades.empty:
                    st.metric("Personal average",f"{prof_grades['grade'].mean():.2f} / 6")
                    st.dataframe(prof_grades[["subject","grade","grade_type","grade_date","comment"]].rename(
                        columns={"subject":"Subject","grade":"Grade","grade_type":"Type","grade_date":"Date","comment":"Comment"}),
                        use_container_width=True,hide_index=True)
                else: st.info("No grades recorded.")
            with st.expander("Edit profile"):
                with st.form("edit_student"):
                    en = st.text_input("Full name",sr["name"])
                    ee = st.text_input("Email",sr["email"])
                    ec = st.text_input("Class",sr["class_name"])
                    notes = st.text_area("Teacher notes",sr["notes"])
                    if st.form_submit_button("Save changes",type="primary"):
                        if en.strip():
                            run_sql("UPDATE students SET name=?,email=?,class_name=?,notes=? WHERE id=?",
                                    (en.strip(),ee.strip(),ec.strip(),notes,sr["id"]))
                            st.success("Student profile updated."); st.rerun()
            with st.expander("Remove student"):
                st.warning("This also removes their grades, attendance and homework records.")
                if st.button("Delete this student",key="delete_student"):
                    run_sql("DELETE FROM students WHERE id=?",(int(sr["id"]),))
                    st.success("Student deleted."); st.rerun()
    with tab2:
        with st.form("add_student",clear_on_submit=True):
            a,b = st.columns(2)
            name = a.text_input("Full name *")
            email = b.text_input("Email")
            cls = a.text_input("Class",value=selected_class)
            note = b.text_input("Teacher notes")
            if st.form_submit_button("＋ Add student",type="primary"):
                if name.strip():
                    run_sql("INSERT INTO students(name,class_name,email,notes) VALUES(?,?,?,?)",
                            (name.strip(),cls.strip() or selected_class,email.strip(),note.strip()))
                    st.success(f"{name} added."); st.rerun()
                else: st.error("Please enter a student name.")
    with tab3:
        st.write("Upload a CSV with at least a **name** column. Optional columns: class_name, email, notes.")
        upload = st.file_uploader("Student roster CSV",type=["csv"])
        if upload:
            try:
                imp = pd.read_csv(upload)
                st.dataframe(imp.head(10),use_container_width=True)
                if "name" not in imp.columns: st.error("CSV must contain a 'name' column.")
                elif st.button("Import students",type="primary"):
                    for _,r in imp.iterrows():
                        if pd.notna(r.get("name")) and str(r.get("name")).strip():
                            run_sql("INSERT INTO students(name,class_name,email,notes) VALUES(?,?,?,?)",
                                    (str(r["name"]).strip(),str(r.get("class_name",selected_class)),
                                     str(r.get("email","")),str(r.get("notes",""))))
                    st.success(f"Imported {len(imp)} rows."); st.rerun()
            except Exception as e: st.error(f"Could not read CSV: {e}")

# ----------------------------- Gradebook ------------------------------------
elif page == "Gradebook":
    page_header("ASSESSMENT CENTER","Gradebook","Record results, review progress and spot learning gaps.")
    t1,t2 = st.tabs(["All grades","Add a grade"])
    with t1:
        if not grades.empty:
            f1,f2 = st.columns(2)
            subj_opts = ["All subjects"]+sorted(grades["subject"].dropna().unique().tolist())
            subject_filter = f1.selectbox("Subject",subj_opts)
            type_opts = ["All types"]+sorted(grades["grade_type"].dropna().unique().tolist())
            type_filter = f2.selectbox("Assessment type",type_opts)
            gv=grades.copy()
            if subject_filter!="All subjects": gv=gv[gv["subject"]==subject_filter]
            if type_filter!="All types": gv=gv[gv["grade_type"]==type_filter]
            st.dataframe(gv[["student_name","subject","grade","max_grade","grade_type","grade_date","comment"]].rename(
                columns={"student_name":"Student","subject":"Subject","grade":"Grade","max_grade":"Maximum","grade_type":"Type","grade_date":"Date","comment":"Comment"}),
                use_container_width=True,hide_index=True)
            st.download_button("⬇ Download filtered grades CSV",gv.to_csv(index=False).encode("utf-8-sig"),
                               "grades.csv","text/csv")
        else: st.info("No grades yet. Add the first result in the next tab.")
    with t2:
        with st.form("add_grade",clear_on_submit=True):
            if class_students.empty: st.warning("Add students first.")
            else:
                a,b = st.columns(2)
                student_name = a.selectbox("Student",class_students["name"].tolist())
                subject = b.selectbox("Subject",["Mathematics","Bulgarian","English","History","Biology","Geography","Physics","Chemistry","Computer Science","Other"])
                c1,c2,c3 = st.columns(3)
                grade_val = c1.number_input("Grade",min_value=0.0,max_value=100.0,value=5.0,step=0.25)
                max_val = c2.number_input("Maximum grade",min_value=0.5,max_value=100.0,value=6.0,step=0.5)
                gtype = c3.selectbox("Assessment type",["Test","Quiz","Homework","Project","Oral","Classwork","Other"])
                gd = st.date_input("Date",value=today)
                comment = st.text_input("Comment (optional)")
                if st.form_submit_button("Save grade",type="primary"):
                    if grade_val<=max_val:
                        sid=int(class_students[class_students["name"]==student_name].iloc[0]["id"])
                        run_sql("INSERT INTO grades(student_id,subject,grade,max_grade,grade_type,grade_date,comment) VALUES(?,?,?,?,?,?,?)",
                                (sid,subject,grade_val,max_val,gtype,gd.isoformat(),comment))
                        st.success("Grade saved."); st.rerun()
                    else: st.error("Grade cannot exceed the maximum.")

# ----------------------------- Homework -------------------------------------
elif page == "Homework":
    page_header("ASSIGNMENTS & DEADLINES","Homework","Create tasks, monitor submissions and keep every deadline visible.")
    t1,t2,t3 = st.tabs(["Assignments","Create assignment","Submission tracker"])
    with t1:
        if homeworks.empty: st.info("No assignments created yet.")
        else:
            for hw in homeworks.itertuples():
                due = date.fromisoformat(hw.due_date)
                state = "Overdue" if due<today else ("Due today" if due==today else f"Due {hw.due_date}")
                st.markdown(f"""<div class="panel" style="margin-bottom:10px"><b>{hw.title}</b>
                <span class="pill">{hw.subject or 'General'}</span><span style="float:right;color:#c4b5fd">{state}</span>
                <div class="small-muted">{hw.description}</div></div>""",unsafe_allow_html=True)
    with t2:
        with st.form("new_homework",clear_on_submit=True):
            title=st.text_input("Assignment title *")
            subject=st.selectbox("Subject",["Mathematics","Bulgarian","English","History","Biology","Geography","Physics","Chemistry","Computer Science","Other"])
            desc=st.text_area("Instructions")
            a,b=st.columns(2)
            assigned=a.date_input("Assigned date",today)
            due=b.date_input("Due date",today+timedelta(days=7))
            maxp=st.number_input("Maximum points",min_value=1.0,value=100.0)
            if st.form_submit_button("Publish assignment",type="primary"):
                if title.strip() and due>=assigned:
                    hid=run_sql("INSERT INTO homework(title,subject,description,assigned_date,due_date,max_points) VALUES(?,?,?,?,?,?)",
                                (title.strip(),subject,desc,assigned.isoformat(),due.isoformat(),maxp))
                    for sid in class_ids:
                        run_sql("INSERT OR IGNORE INTO homework_status(homework_id,student_id,status) VALUES(?,?,?)",
                                (hid,int(sid),"Not submitted"))
                    st.success("Assignment created and added to the active class."); st.rerun()
                else: st.error("Enter a title and make sure the due date is not before the assigned date.")
    with t3:
        if homeworks.empty or class_students.empty: st.info("Create an assignment and add students to use the tracker.")
        else:
            hw_name=st.selectbox("Assignment",homeworks["title"].tolist())
            hw=homeworks[homeworks["title"]==hw_name].iloc[0]
            for _,stu in class_students.iterrows():
                hs=read_df("""SELECT * FROM homework_status WHERE homework_id=? AND student_id=?""",
                           (int(hw["id"]),int(stu["id"])))
                old=hs.iloc[0] if not hs.empty else None
                with st.expander(stu["name"] + (" · "+old["status"] if old is not None else "")):
                    with st.form(f"hw_{int(hw['id'])}_{int(stu['id'])}"):
                        status=st.selectbox("Submission status",["Not submitted","In progress","Submitted","Late"],
                                            index=["Not submitted","In progress","Submitted","Late"].index(old["status"]) if old is not None and old["status"] in ["Not submitted","In progress","Submitted","Late"] else 0)
                        score=st.number_input("Score (optional)",min_value=0.0,max_value=float(hw["max_points"]),value=float(old["score"]) if old is not None and pd.notna(old["score"]) else 0.0)
                        feedback=st.text_input("Feedback",value=old["feedback"] if old is not None else "")
                        if st.form_submit_button("Save status"):
                            run_sql("""INSERT INTO homework_status(homework_id,student_id,status,score,feedback)
                                       VALUES(?,?,?,?,?) ON CONFLICT(homework_id,student_id) DO UPDATE SET
                                       status=excluded.status,score=excluded.score,feedback=excluded.feedback""",
                                    (int(hw["id"]),int(stu["id"]),status,score if status=="Submitted" or score>0 else None,feedback))
                            st.success("Submission updated."); st.rerun()

# ----------------------------- Attendance -----------------------------------
elif page == "Attendance":
    page_header("DAILY REGISTER","Attendance","Take attendance and review attendance patterns.")
    d=st.date_input("Attendance date",today)
    if class_students.empty: st.info("Add students first.")
    else:
        st.caption("Choose a status for each student, then save the register.")
        with st.form("attendance_form"):
            statuses={}
            for _,s in class_students.iterrows():
                existing=read_df("SELECT status FROM attendance WHERE student_id=? AND attendance_date=?",(int(s["id"]),d.isoformat()))
                default=existing.iloc[0]["status"] if not existing.empty else "Present"
                statuses[int(s["id"])]=(s["name"],st.selectbox(s["name"],["Present","Absent","Late","Excused"],
                    index=["Present","Absent","Late","Excused"].index(default),key=f"att_{s['id']}"))
            if st.form_submit_button("Save attendance",type="primary"):
                for sid,(nm,status) in statuses.items():
                    run_sql("""INSERT INTO attendance(student_id,attendance_date,status) VALUES(?,?,?)
                               ON CONFLICT(student_id,attendance_date) DO UPDATE SET status=excluded.status""",
                            (sid,d.isoformat(),status))
                st.success("Attendance saved."); st.rerun()
    st.markdown("### Attendance summary")
    att=attendance[attendance["class_name"]==selected_class] if not attendance.empty else attendance
    if not att.empty:
        summary=att.groupby("status").size().reset_index(name="Count")
        fig=px.pie(summary,names="status",values="Count",hole=.65,color_discrete_sequence=["#7c6cf2","#ef6687","#f5b95c","#45c6a5"])
        fig.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",height=280,margin=dict(t=10,b=10,l=0,r=0))
        st.plotly_chart(fig,use_container_width=True)
        st.dataframe(att[["attendance_date","student_name","status","note"]].rename(
            columns={"attendance_date":"Date","student_name":"Student","status":"Status","note":"Note"}),
            use_container_width=True,hide_index=True)
    else: st.info("Attendance records will appear here.")

# ----------------------------- Analytics ------------------------------------
elif page == "Analytics":
    page_header("INSIGHTS & PERFORMANCE","Class analytics","Turn your gradebook into useful insights and find where students need support.")
    if class_averages.empty or class_averages["grade_count"].sum()==0:
        st.info("Add grades to unlock class analytics.")
    else:
        a,b,c=st.columns(3)
        a.metric("Class average",f"{grades['grade'].mean():.2f} / 6" if not grades.empty else "—")
        a2=class_averages["average"].dropna()
        b.metric("Highest student average",f"{a2.max():.2f}" if not a2.empty else "—")
        c.metric("Students with grades",int((class_averages["grade_count"]>0).sum()))
        left,right=st.columns(2)
        with left:
            st.markdown("### Average by student")
            chart=class_averages.dropna(subset=["average"]).sort_values("average")
            fig=px.bar(chart,x="average",y="name",orientation="h",color="average",
                       color_continuous_scale=["#ef6687","#8b7cff","#42c9a5"],range_color=(0,6))
            fig.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                              height=400,margin=dict(l=5,r=5,t=10,b=5),coloraxis_showscale=False,
                              xaxis=dict(range=[0,6],title="Average grade"),yaxis_title="")
            st.plotly_chart(fig,use_container_width=True)
        with right:
            st.markdown("### Subject performance")
            if not grades.empty:
                bysub=grades.groupby("subject",as_index=False)["grade"].mean().sort_values("grade")
                fig2=px.bar(bysub,x="subject",y="grade",color_discrete_sequence=["#8b7cff"])
                fig2.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                                   height=400,margin=dict(l=5,r=5,t=10,b=5),yaxis=dict(range=[0,6],title="Average grade"),
                                   xaxis_title="")
                st.plotly_chart(fig2,use_container_width=True)
        st.markdown("### Students who may need extra support")
        support=class_averages[(class_averages["average"]<4.0)&(class_averages["grade_count"]>0)]
        if support.empty: st.success("No student currently has an average below 4.00.")
        else:
            st.dataframe(support[["name","average","lowest","grade_count"]].rename(
                columns={"name":"Student","average":"Average","lowest":"Lowest grade","grade_count":"Grades"}),
                use_container_width=True,hide_index=True)
        st.markdown("### Grade trends over time")
        if not grades.empty:
            trend=grades.copy()
            trend["grade_date"]=pd.to_datetime(trend["grade_date"])
            trend=trend.groupby("grade_date",as_index=False)["grade"].mean()
            line=px.line(trend,x="grade_date",y="grade",markers=True)
            line.update_traces(line_color="#9a8cff",marker_size=8)
            line.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                               height=300,margin=dict(t=10,b=5,l=5,r=5),yaxis=dict(range=[0,6],title="Average grade"))
            st.plotly_chart(line,use_container_width=True)

# ----------------------------- AI Teacher -----------------------------------
elif page == "AI Teacher":
    page_header("YOUR AI CO-TEACHER","Ask your teaching assistant. ✨",
                "Ask about class performance, request lesson ideas or get help interpreting your classroom data.")
    st.info("Privacy note: the local model runs on this computer when available. Avoid entering sensitive personal information. Student names and grades are stored locally in the app database.")
    with st.expander("🧠 Set up local Qwen AI (Alibaba ModelScope)",expanded=not st.session_state.get("qwen_ready",False)):
        st.write("The first setup downloads a small Qwen instruction model. No API key is required. It may need several minutes and around 1–2 GB of disk space, plus additional RAM.")
        model_choice=st.selectbox("Local model",["Qwen/Qwen2.5-0.5B-Instruct","Qwen/Qwen2.5-1.5B-Instruct"])
        if st.button("Download / load Qwen locally",type="primary"):
            with st.spinner("Loading Qwen from ModelScope. The first download can take a while..."):
                try:
                    from modelscope import snapshot_download
                    from transformers import AutoTokenizer, AutoModelForCausalLM
                    import torch
                    model_dir=snapshot_download(model_choice)
                    tokenizer=AutoTokenizer.from_pretrained(model_dir,trust_remote_code=True)
                    model=AutoModelForCausalLM.from_pretrained(
                        model_dir,trust_remote_code=True,
                        torch_dtype=torch.float32,
                        low_cpu_mem_usage=True,
                        device_map="cpu"
                    )
                    st.session_state.qwen_tokenizer=tokenizer
                    st.session_state.qwen_model=model
                    st.session_state.qwen_ready=True
                    st.session_state.qwen_name=model_choice
                    st.success(f"{model_choice} is ready on CPU.")
                except Exception as e:
                    st.session_state.qwen_ready=False
                    st.error(f"Could not load Qwen: {e}")
                    st.caption("You can still use the built-in data-aware assistant below, or install the requirements and try again.")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history=[]
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    prompt=st.chat_input("Ask something about your class...")
    def local_context():
        av=class_averages.fillna(0).to_dict("records")
        subj=grades.groupby("subject")["grade"].mean().round(2).to_dict() if not grades.empty else {}
        pending_rows=read_df("""SELECT h.title,hs.status,s.name FROM homework_status hs JOIN homework h ON h.id=hs.homework_id
                                JOIN students s ON s.id=hs.student_id WHERE s.class_name=? AND hs.status!='Submitted'""",(selected_class,))
        return {"class":selected_class,"students":len(class_students),"class_average":round(float(grades["grade"].mean()),2) if not grades.empty else None,
                "student_averages":av,"subject_averages":subj,"pending_homework":pending_rows.to_dict("records")}
    def fallback_answer(q,ctx):
        ql=q.lower()
        ranked=sorted([x for x in ctx["student_averages"] if x.get("average") is not None and x["grade_count"]>0],
                      key=lambda x:x["average"],reverse=True)
        if any(w in ql for w in ["best","top","най-добр","отличник","първи"]):
            if ranked:
                x=ranked[0]; return f"🏆 **Top student in {ctx['class']}: {x['name']}**, with an average of **{x['average']:.2f}/6** across {x['grade_count']} grades."
            return "There are no recorded grades yet, so I can't rank students."
        if any(w in ql for w in ["average","средно","среден успех","средноаритмет"]):
            return f"The current arithmetic mean of all recorded grades in **{ctx['class']}** is **{ctx['class_average'] if ctx['class_average'] is not None else 'not available'}**."
        if any(w in ql for w in ["weak","support","need help","слаб","помощ"]):
            low=[x for x in ranked if x["average"]<4]
            if low: return "Students to check in with: " + ", ".join(f"**{x['name']}** ({x['average']:.2f})" for x in low) + ". Consider a short check-in and targeted practice."
            return "No student currently has an average below 4.00. You could still review the lowest individual grades and subject averages."
        if any(w in ql for w in ["subject","предмет"]):
            if ctx["subject_averages"]:
                return "Average by subject: " + "; ".join(f"**{k}**: {v:.2f}" for k,v in ctx["subject_averages"].items())
            return "There are no subject results yet."
        if any(w in ql for w in ["homework","домаш"]):
            if ctx["pending_homework"]:
                return "Homework needing attention:\\n" + "\\n".join(f"- {x['name']} — {x['title']} ({x['status']})" for x in ctx["pending_homework"][:12])
            return "There are no unsubmitted or in-progress homework records for this class."
        return (f"I'm your classroom assistant for **{ctx['class']}**. I can analyse your class data. "
                "Try asking: *Who is the top student?*, *What is the class average?*, "
                "*Which students need support?*, *How is each subject going?* or *Who hasn't submitted homework?*")
    if prompt:
        st.session_state.chat_history.append({"role":"user","content":prompt})
        ctx=local_context()
        answer=""
        if st.session_state.get("qwen_ready",False):
            try:
                tok=st.session_state.qwen_tokenizer
                mdl=st.session_state.qwen_model
                system=("You are a helpful, professional teacher assistant. Answer clearly and concisely. "
                        "Use the supplied classroom data accurately. Do not invent grades or student facts. "
                        "Suggest supportive, constructive teaching actions. You can answer in the language the user uses.")
                messages=[{"role":"system","content":system},
                          {"role":"user","content":"Classroom data (JSON): "+json.dumps(ctx,ensure_ascii=False,default=str)+"\\n\\nQuestion: "+prompt}]
                text_in=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
                inputs=tok(text_in,return_tensors="pt")
                output=mdl.generate(**inputs,max_new_tokens=280,do_sample=True,temperature=0.65,top_p=0.9)
                answer=tok.decode(output[0][inputs["input_ids"].shape[1]:],skip_special_tokens=True).strip()
            except Exception as e:
                answer=f"Qwen ran into an issue, so here's the built-in assistant instead.\\n\\n{fallback_answer(prompt,ctx)}"
        else:
            answer=fallback_answer(prompt,ctx)
        st.session_state.chat_history.append({"role":"assistant","content":answer})
        st.rerun()
    if st.session_state.chat_history:
        if st.button("Clear conversation"):
            st.session_state.chat_history=[]; st.rerun()

# ----------------------------- Reports --------------------------------------
elif page == "Reports & Export":
    page_header("YOUR CLASSROOM DATA","Reports & exports","Download your data for records, parents' meetings or further analysis.")
    st.markdown("### Quick class report")
    if not class_averages.empty:
        report=class_averages.copy()
        report["average"]=report["average"].round(2)
        st.dataframe(report[["name","class_name","grade_count","average","lowest","highest"]].rename(
            columns={"name":"Student","class_name":"Class","grade_count":"Number of grades","average":"Average","lowest":"Lowest","highest":"Highest"}),
            use_container_width=True,hide_index=True)
    st.markdown("### Download data")
    d1,d2,d3=st.columns(3)
    with d1:
        st.download_button("⬇ Students CSV",students.to_csv(index=False).encode("utf-8-sig"),"students.csv","text/csv",use_container_width=True)
    with d2:
        st.download_button("⬇ Grades CSV",all_grades.to_csv(index=False).encode("utf-8-sig"),"grades.csv","text/csv",use_container_width=True)
    with d3:
        st.download_button("⬇ Homework CSV",homeworks.to_csv(index=False).encode("utf-8-sig"),"homework.csv","text/csv",use_container_width=True)
    st.caption("CSV files open in Excel, Google Sheets and most spreadsheet applications.")

# ----------------------------- Settings -------------------------------------
elif page == "Settings":
    page_header("PREFERENCES & DATA","Settings","Customise your classroom workspace and manage local data.")
    st.markdown("### Class management")
    with st.form("new_class"):
        new_class=st.text_input("Create a class name",placeholder="e.g. Class 8B")
        if st.form_submit_button("Add class"):
            if new_class.strip():
                # Create a placeholder student is not appropriate; class appears when a student is assigned.
                st.session_state["new_class_hint"]=new_class.strip()
                st.success(f"Class name '{new_class.strip()}' is ready. Assign it when adding or editing a student.")
    st.markdown("### Database")
    st.write(f"Local database: `{DB_PATH}`")
    st.warning("Your data is saved in teacher_dashboard.db next to app.py. Make a backup before moving or deleting it.")
    if st.button("Create downloadable database backup"):
        with open(DB_PATH,"rb") as f: data=f.read()
        st.download_button("Download database backup",data,"teacher_dashboard_backup.db","application/octet-stream")
    st.markdown("### Demo data")
    st.caption("The first launch includes sample students and grades so you can explore the dashboard. Delete them individually or replace them with your own class roster.")
    st.markdown("### About")
    st.write("ClassroomOS · Local-first teacher workspace · Built with Streamlit, SQLite, Plotly and Alibaba Qwen via ModelScope.")
