import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from database import (
    init_db, create_user, authenticate, create_exam,
    list_exams, get_exam, add_question, get_questions,
    save_attempt, get_attempts, list_students, count_records,
    delete_exam
)

st.set_page_config(
    page_title="Examora | Advanced Examination System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()

# ---------------- PROFESSIONAL DESIGN ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: linear-gradient(135deg,#08111f,#101d32,#0b1423);
    color: #ffffff;
}

[data-testid="stSidebar"] {
    background: #0d192b;
    border-right: 1px solid #263b5c;
}

.hero {
    background: linear-gradient(120deg,#173c70,#12233c);
    border: 1px solid #345782;
    border-radius: 20px;
    padding: 30px;
    margin-bottom: 25px;
}

.hero h1 {
    color: white;
    font-size: 36px;
    font-weight: 800;
}

.hero p {
    color: #c5d7f2;
}

.metric {
    background: #14243b;
    border: 1px solid #304967;
    border-radius: 15px;
    padding: 20px;
    margin-bottom: 10px;
}

.metric-label {
    color: #a9bdd9;
    font-size: 13px;
    text-transform: uppercase;
}

.metric-value {
    color: white;
    font-size: 30px;
    font-weight: 800;
}

div.stButton > button {
    background: #2563eb;
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    min-height: 42px;
}

div.stButton > button:hover {
    background: #1d4ed8;
    color: white;
}

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {
    background: #14243b;
    color: white;
    border-radius: 8px;
}

</style>
""", unsafe_allow_html=True)


# ---------------- REUSABLE FUNCTIONS ----------------

def hero(title, subtitle):
    st.markdown(
        f"""
        <div class="hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def metric(label, value):
    st.markdown(
        f"""
        <div class="metric">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def logout():
    for key in [
        "user_id", "username", "role",
        "active_exam", "exam_deadline"
    ]:
        st.session_state.pop(key, None)
    st.rerun()


# ---------------- LOGIN AND REGISTRATION ----------------

def login_page():

    hero(
        "EXAMORA",
        "Advanced Examination and Academic Management System"
    )

    left, right = st.columns([1.2, 1])

    with left:
        st.subheader("Welcome to Examora")

        st.markdown("""
        ### Smart Digital Examination Platform

        - Secure user authentication
        - Intelligent examination management
        - Automated result evaluation
        - Student performance analytics
        - Academic progress monitoring
        - Professional reporting system
        """)

    with right:

        login_tab, register_tab = st.tabs(
            ["Login", "Register Student"]
        )

        with login_tab:

            st.subheader("Account Login")

            username = st.text_input(
                "Username",
                key="login_username"
            )

            password = st.text_input(
                "Password",
                type="password",
                key="login_password"
            )

            if st.button("Sign In", use_container_width=True):

                user = authenticate(username.strip(), password)

                if user:

                    st.session_state.user_id = user["id"]
                    st.session_state.username = user["username"]
                    st.session_state.role = user["role"]

                    st.rerun()

                else:
                    st.error("Invalid username or password.")

        with register_tab:

            st.subheader("Create Student Account")

            full_name = st.text_input("Full Name")
            new_username = st.text_input("Create Username")
            email = st.text_input("Email Address")

            new_password = st.text_input(
                "Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            if st.button("Create Account", use_container_width=True):

                if not all([
                    full_name.strip(),
                    new_username.strip(),
                    email.strip(),
                    new_password
                ]):
                    st.error("Please complete all fields.")

                elif new_password != confirm_password:
                    st.error("Passwords do not match.")

                elif len(new_password) < 8:
                    st.error("Password must contain at least 8 characters.")

                else:
                    try:
                        create_user(
                            full_name.strip(),
                            new_username.strip(),
                            email.strip(),
                            new_password,
                            "student"
                        )

                        st.success(
                            "Account created successfully. Please login."
                        )

                    except ValueError as error:
                        st.error(str(error))


# ---------------- ADMIN DASHBOARD ----------------

def admin_dashboard():

    hero(
        "Admin Control Center",
        "Manage examinations, students and academic performance."
    )

    data = count_records()

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric("Total Students", data["students"])

    with c2:
        metric("Examinations", data["exams"])

    with c3:
        metric("Question Bank", data["questions"])

    with c4:
        metric("Submissions", data["attempts"])

    st.subheader("Academic Analytics")

    attempts = get_attempts()

    if attempts:

        df = pd.DataFrame(attempts)

        left, right = st.columns(2)

        with left:
            st.markdown("### Examination Activity")
            st.bar_chart(
                df.groupby("exam_title")["score"].count()
            )

        with right:
            st.markdown("### Student Performance")
            st.bar_chart(
                df.groupby("exam_title")["percentage"].mean()
            )

        st.markdown("### Recent Submissions")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Analytics will appear after examinations are completed.")


# ---------------- EXAMINATION MANAGEMENT ----------------

def examination_management():

    hero(
        "Examination Management",
        "Create and manage digital examinations."
    )

    tab1, tab2 = st.tabs([
        "Create Examination",
        "Manage Examinations"
    ])

    with tab1:

        with st.form("create_exam_form"):

            title = st.text_input("Examination Title")
            subject = st.text_input("Subject")

            description = st.text_area(
                "Examination Instructions"
            )

            col1, col2, col3 = st.columns(3)

            duration = col1.number_input(
                "Duration (Minutes)",
                min_value=1,
                max_value=300,
                value=30
            )

            marks = col2.number_input(
                "Total Marks",
                min_value=1,
                max_value=1000,
                value=20
            )

            status = col3.selectbox(
                "Status",
                ["Draft", "Published"]
            )

            submitted = st.form_submit_button(
                "Create Examination",
                use_container_width=True
            )

        if submitted:

            if not title.strip() or not subject.strip():
                st.error("Title and subject are required.")

            else:

                create_exam(
                    title.strip(),
                    subject.strip(),
                    description,
                    int(duration),
                    int(marks),
                    status.lower()
                )

                st.success("Examination created successfully.")

    with tab2:

        exams = list_exams()

        if exams:

            for exam in exams:

                with st.expander(exam["title"]):

                    st.write("Subject:", exam["subject"])
                    st.write("Duration:", exam["duration_minutes"])
                    st.write("Marks:", exam["total_marks"])
                    st.write("Status:", exam["status"])

                    questions = get_questions(exam["id"])

                    st.write("Total Questions:", len(questions))

                    if st.button(
                        "Delete Examination",
                        key=f'delete_{exam["id"]}'
                    ):

                        delete_exam(exam["id"])
                        st.success("Examination deleted.")
                        st.rerun()

        else:
            st.info("No examinations created yet.")


# ---------------- QUESTION BANK ----------------

def question_bank():

    hero(
        "Question Bank",
        "Create and organize examination questions."
    )

    exams = list_exams()

    if not exams:
        st.warning("Create an examination first.")
        return

    exam_options = {
        f'{e["title"]} (ID {e["id"]})': e["id"]
        for e in exams
    }

    selected = st.selectbox(
        "Select Examination",
        list(exam_options.keys())
    )

    exam_id = exam_options[selected]

    with st.form("question_form"):

        question_type = st.selectbox(
            "Question Type",
            ["MCQ", "True / False", "Short Answer"]
        )

        question = st.text_area("Question")

        marks = st.number_input(
            "Question Marks",
            min_value=1,
            value=1
        )

        options = []
        answer = ""

        if question_type == "MCQ":

            a, b = st.columns(2)

            options = [
                a.text_input("Option A"),
                b.text_input("Option B"),
                a.text_input("Option C"),
                b.text_input("Option D")
            ]

            answer = st.selectbox(
                "Correct Option",
                ["A", "B", "C", "D"]
            )

        elif question_type == "True / False":

            answer = st.radio(
                "Correct Answer",
                ["True", "False"],
                horizontal=True
            )

        else:

            answer = st.text_input(
                "Expected Answer"
            )

        explanation = st.text_area(
            "Answer Explanation"
        )

        submitted = st.form_submit_button(
            "Add Question",
            use_container_width=True
        )

    if submitted:

        if not question.strip():
            st.error("Question is required.")

        elif question_type == "MCQ" and not all(
            option.strip() for option in options
        ):
            st.error("Complete all four options.")

        elif not answer.strip():
            st.error("Correct answer is required.")

        else:

            add_question(
                exam_id,
                question_type.lower(),
                question.strip(),
                options,
                answer,
                int(marks),
                explanation
            )

            st.success("Question added successfully.")
            st.rerun()

    st.subheader("Existing Questions")

    questions = get_questions(exam_id)

    for index, q in enumerate(questions, 1):

        with st.expander(f'Question {index}'):

            st.write(q["question_text"])
            st.write("Marks:", q["marks"])
            st.write("Type:", q["question_type"])


# ---------------- STUDENT DASHBOARD ----------------

def student_dashboard():

    hero(
        "Student Dashboard",
        f'Welcome {st.session_state.username}',
    )

    student_id = st.session_state.user_id

    attempts = get_attempts(student_id=student_id)

    exams = [
        exam for exam in list_exams()
        if exam["status"] == "published"
    ]

    average = (
        sum(a["percentage"] for a in attempts) / len(attempts)
        if attempts else 0
    )

    c1, c2, c3 = st.columns(3)

    with c1:
        metric("Available Exams", len(exams))

    with c2:
        metric("Completed Exams", len(attempts))

    with c3:
        metric("Average Performance", f"{average:.1f}%")

    st.subheader("Available Examinations")

    for exam in exams:

        questions = get_questions(exam["id"])

        previous = any(
            a["exam_id"] == exam["id"]
            for a in attempts
        )

        with st.expander(exam["title"]):

            st.write("Subject:", exam["subject"])
            st.write("Duration:", exam["duration_minutes"], "minutes")
            st.write("Total Questions:", len(questions))
            st.write(exam["description"])

            if previous:
                st.info("You have already attempted this exam.")

            elif not questions:
                st.warning("Questions have not been added yet.")

            elif st.button(
                "Start Examination",
                key=f'start_{exam["id"]}'
            ):

                st.session_state.active_exam = exam["id"]

                st.session_state.exam_deadline = (
                    datetime.utcnow()
                    + timedelta(minutes=exam["duration_minutes"])
                ).isoformat()

                st.rerun()

    st.subheader("Recent Results")

    if attempts:

        st.dataframe(
            pd.DataFrame(attempts),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Your examination results will appear here.")


# ---------------- RUN EXAM ----------------

def run_exam():

    exam_id = st.session_state.active_exam

    exam = get_exam(exam_id)

    if not exam:
        st.session_state.pop("active_exam", None)
        st.rerun()

    questions = get_questions(exam_id)

    deadline = datetime.fromisoformat(
        st.session_state.exam_deadline
    )

    remaining = max(
        0,
        int((deadline - datetime.utcnow()).total_seconds())
    )

    minutes, seconds = divmod(remaining, 60)

    hero(
        exam["title"],
        f'{exam["subject"]} | Examination in Progress'
    )

    st.warning(
        f"Time Remaining: {minutes:02d}:{seconds:02d}"
    )

    if remaining == 0:
        st.error("Time has expired. Submit your examination.")

    answers = {}

    with st.form("student_exam_form"):

        for index, q in enumerate(questions, 1):

            st.markdown(
                f'### Question {index}: {q["question_text"]}'
            )

            st.caption(f'Marks: {q["marks"]}')

            qtype = q["question_type"]

            if qtype == "mcq":

                answers[str(q["id"])] = st.radio(
                    "Select an option",
                    q["options"],
                    index=None,
                    key=f'answer_{q["id"]}'
                )

            elif qtype == "true / false":

                answers[str(q["id"])] = st.radio(
                    "Select answer",
                    ["True", "False"],
                    index=None,
                    horizontal=True,
                    key=f'answer_{q["id"]}'
                )

            else:

                answers[str(q["id"])] = st.text_area(
                    "Your Answer",
                    key=f'answer_{q["id"]}'
                )

            st.divider()

        submitted = st.form_submit_button(
            "Submit Examination",
            use_container_width=True
        )

    if submitted or remaining == 0:

        score = 0
        details = []

        for q in questions:

            given = (
                answers.get(str(q["id"])) or ""
            ).strip()

            correct = q["correct_answer"].strip()

            if q["question_type"] == "mcq":

                index = {
                    "A": 0,
                    "B": 1,
                    "C": 2,
                    "D": 3
                }.get(correct, 0)

                expected = q["options"][index]

                is_correct = (
                    given.casefold() == expected.casefold()
                )

            elif q["question_type"] == "true / false":

                expected = correct

                is_correct = (
                    given.casefold() == expected.casefold()
                )

            else:

                expected = correct

                is_correct = (
                    bool(given)
                    and given.casefold() == expected.casefold()
                )

            earned = q["marks"] if is_correct else 0

            score += earned

            details.append({
                "question": q["question_text"],
                "your_answer": given,
                "correct_answer": expected,
                "marks_awarded": earned,
                "max_marks": q["marks"],
                "explanation": q["explanation"]
            })

        maximum = sum(q["marks"] for q in questions)

        save_attempt(
            st.session_state.user_id,
            exam_id,
            score,
            maximum,
            answers,
            details
        )

        st.session_state.pop("active_exam", None)
        st.session_state.pop("exam_deadline", None)

        st.session_state.exam_result = {
            "score": score,
            "maximum": maximum,
            "details": details
        }

        st.rerun()


# ---------------- RESULTS AND REPORTS ----------------

def results_page():

    hero(
        "Examination Results",
        "Review academic performance and assessment outcomes."
    )

    if st.session_state.get("exam_result"):

        result = st.session_state.pop("exam_result")

        percentage = (
            result["score"] / result["maximum"] * 100
            if result["maximum"] else 0
        )

        st.success(
            f'Your Result: {result["score"]} / '
            f'{result["maximum"]} ({percentage:.1f}%)'
        )

        for index, item in enumerate(result["details"], 1):

            with st.expander(f"Question {index}"):

                st.write(item["question"])

                st.write(
                    "Your Answer:",
                    item["your_answer"] or "Not answered"
                )

                st.write(
                    "Correct Answer:",
                    item["correct_answer"]
                )

                st.write(
                    f'Marks: {item["marks_awarded"]}/'
                    f'{item["max_marks"]}'
                )

                if item["explanation"]:
                    st.info(item["explanation"])

    student_id = (
        st.session_state.user_id
        if st.session_state.role == "student"
        else None
    )

    attempts = get_attempts(student_id=student_id)

    if attempts:

        df = pd.DataFrame(attempts)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        if st.session_state.role == "admin":

            st.download_button(
                "Download Results CSV",
                df.to_csv(index=False).encode("utf-8"),
                "examora_results.csv",
                "text/csv"
            )

# ---------------- MAIN APPLICATION ROUTING ----------------

if "user_id" not in st.session_state:

    login_page()

else:

    with st.sidebar:

        st.title("🎓 EXAMORA")
        st.caption("Advanced Examination System")

        st.divider()

        st.write("Logged in as:")
        st.success(st.session_state.username)

        st.write("Role:", st.session_state.role)

        if st.session_state.role == "admin":

            selected_page = st.radio(
                "Navigation",
                [
                    "Admin Dashboard",
                    "Examination Management",
                    "Question Bank",
                    "Results & Reports"
                ]
            )

        else:

            selected_page = st.radio(
                "Navigation",
                [
                    "Student Dashboard",
                    "My Results"
                ]
            )

        st.divider()

        if st.button("Logout", use_container_width=True):
            logout()

    # Examination in progress
    if "active_exam" in st.session_state:

        run_exam()

    # Admin pages
    elif st.session_state.role == "admin":

        if selected_page == "Admin Dashboard":
            admin_dashboard()

        elif selected_page == "Examination Management":
            examination_management()

        elif selected_page == "Question Bank":
            question_bank()

        elif selected_page == "Results & Reports":
            results_page()

    # Student pages
    elif st.session_state.role == "student":

        if selected_page == "Student Dashboard":
            student_dashboard()

        elif selected_page == "My Results":
            results_page()

    else:

        st.error("Invalid user role. Please contact administrator.")
    
  
