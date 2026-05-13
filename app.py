from __future__ import annotations

import random
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List

import streamlit as st


st.set_page_config(page_title="AI Interviewer Pro", page_icon="🎤", layout="wide")


QUESTION_BANK: Dict[str, Dict[str, List[str]]] = {
    "Software Engineer": {
        "General": [
            "Tell me about yourself.",
            "Why do you want this role?",
            "What are your biggest strengths and weaknesses?",
            "Tell me about a project you are proud of.",
            "Where do you see yourself in the next 2 years?",
        ],
        "Technical": [
            "Explain the difference between an array and a linked list.",
            "What is the difference between a process and a thread?",
            "How does hashing work in a hash map?",
            "What is time complexity? Give an example.",
            "Explain OOP principles with examples.",
            "What happens when you type a URL in the browser and press Enter?",
        ],
        "Behavioral": [
            "Tell me about a time you worked in a team.",
            "Describe a time you handled a conflict.",
            "Tell me about a mistake you made and how you fixed it.",
            "How do you manage deadlines under pressure?",
            "Describe a situation where you showed leadership.",
        ],
    },
    "Data Analyst": {
        "General": [
            "Tell me about yourself.",
            "Why are you interested in data analytics?",
            "What tools do you use to analyze data?",
            "What makes a good dashboard?",
            "How do you prioritize tasks when you have multiple requests?",
        ],
        "Technical": [
            "What is the difference between SQL INNER JOIN and LEFT JOIN?",
            "Explain the concept of data cleaning.",
            "How do you handle missing values in a dataset?",
            "What is the difference between correlation and causation?",
            "How would you find duplicates in a table?",
        ],
        "Behavioral": [
            "Tell me about a time you had to explain data to a non-technical person.",
            "Describe a time you solved a problem with data.",
            "Tell me about a deadline you had to meet.",
            "Describe how you handle feedback.",
            "Tell me about a time you found an error in your work.",
        ],
    },
    "Product / Business": {
        "General": [
            "Tell me about yourself.",
            "Why do you want to work in this domain?",
            "What product have you used and why do you like it?",
            "How do you handle uncertainty?",
            "What motivates you?",
        ],
        "Technical": [
            "How would you measure product success?",
            "What is the difference between KPI and metric?",
            "How do you prioritize features?",
            "How would you improve user retention?",
            "How do you analyze customer feedback?",
        ],
        "Behavioral": [
            "Tell me about a time you influenced someone without authority.",
            "Describe a time you made a data-backed decision.",
            "Tell me about a time you handled ambiguity.",
            "Describe a time you failed and learned from it.",
            "How do you work with a team that disagrees with you?",
        ],
    },
}

ROLE_KEYWORDS = {
    "Software Engineer": ["java", "python", "oop", "thread", "sql", "api", "backend", "frontend", "algorithm", "database", "spring", "react"],
    "Data Analyst": ["sql", "excel", "power bi", "tableau", "dashboard", "dataset", "analysis", "python", "pandas", "metrics", "insight"],
    "Product / Business": ["kpi", "metric", "user", "retention", "stakeholder", "roadmap", "feature", "customer", "business", "experiment", "conversion"],
}

STAR_HINTS = ["situation", "task", "action", "result"]
STRONG_WORDS = [
    "built", "improved", "reduced", "increased", "led", "designed", "implemented",
    "analyzed", "resolved", "delivered", "optimized", "collaborated", "automated",
    "created", "shipped", "deployed", "refactored", "validated",
]
STOPWORDS = {
    "about", "after", "again", "also", "and", "any", "are", "because", "been", "before", "being",
    "between", "could", "did", "does", "doing", "during", "each", "from", "have", "into", "like",
    "made", "more", "most", "need", "next", "only", "over", "some", "such", "that", "their", "them",
    "then", "there", "these", "they", "this", "those", "through", "under", "used", "what",
    "when", "where", "which", "while", "with", "would", "your", "you", "tell", "me", "role",
    "why", "how", "want", "interested", "working", "work", "project",
}


@dataclass
class QuestionCard:
    question: str
    category: str
    difficulty: str
    tags: List[str]
    follow_up: str


@dataclass
class Feedback:
    score: int
    breakdown: Dict[str, int]
    strengths: List[str]
    improvements: List[str]
    model_answer_points: List[str]
    interviewer_note: str


def init_state() -> None:
    defaults = {
        "started": False,
        "questions": [],
        "current_index": 0,
        "answers": [],
        "feedback": [],
        "candidate_name": "Candidate",
        "role": "Software Engineer",
        "mode": "General",
        "num_questions": 5,
        "company": "Target Company",
        "job_desc": "",
        "interview_started_at": None,
        "last_answer_time": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def extract_keywords_from_text(text: str, limit: int = 8) -> List[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z+.#-]{1,}", text.lower())
    cleaned: List[str] = []
    for word in words:
        if word in STOPWORDS:
            continue
        if len(word) < 3:
            continue
        cleaned.append(word)
    seen: List[str] = []
    for word in cleaned:
        if word not in seen:
            seen.append(word)
    return seen[:limit]


def build_question_card(question: str, category: str, job_desc: str, role: str) -> QuestionCard:
    jd_tags = extract_keywords_from_text(job_desc, limit=4) if job_desc.strip() else []
    role_tags = ROLE_KEYWORDS.get(role, [])[:3]
    tags = list(dict.fromkeys((jd_tags + role_tags)[:5]))

    q = question.lower()
    if "tell me about yourself" in q:
        follow_up = "What part of your background is most relevant to this role?"
    elif any(token in q for token in ["project", "time", "situation", "conflict", "mistake"]):
        follow_up = "What did you learn from that experience, and what would you do differently now?"
    elif any(token in q for token in ["array", "linked list", "thread", "hash", "time complexity", "oop", "browser", "url"]):
        follow_up = "Can you give a real-world example where this concept matters?"
    else:
        follow_up = "Can you explain your answer with one concrete example?"

    difficulty = "Medium"
    if category == "Behavioral":
        difficulty = "Easy"

    return QuestionCard(
        question=question,
        category=category,
        difficulty=difficulty,
        tags=tags,
        follow_up=follow_up,
    )


def pick_questions(role: str, mode: str, num_questions: int, job_desc: str) -> List[QuestionCard]:
    pool = QUESTION_BANK.get(role, QUESTION_BANK["Software Engineer"])
    source = pool.get(mode, pool["General"])[:]

    jd_tags = extract_keywords_from_text(job_desc, limit=3)
    if jd_tags:
        source = source + [f"How have you worked with {', '.join(jd_tags[:2])} in a real project?"]

    random.shuffle(source)

    cards: List[QuestionCard] = []
    for q in source[: min(num_questions, len(source))]:
        cards.append(build_question_card(q, mode, job_desc, role))
    return cards


def score_answer(question: str, answer: str, role: str, job_desc: str) -> Feedback:
    text = answer.strip()
    lowered = text.lower()
    breakdown = {"clarity": 0, "relevance": 0, "structure": 0, "impact": 0, "detail": 0}
    strengths: List[str] = []
    improvements: List[str] = []

    word_count = len(re.findall(r"\w+", text))
    if word_count >= 80:
        breakdown["detail"] = 2
        strengths.append("You gave a detailed answer.")
    elif word_count >= 40:
        breakdown["detail"] = 1
        strengths.append("Your answer has a reasonable amount of detail.")
    else:
        improvements.append("Add more depth. A strong answer usually has 4 to 6 clear sentences.")

    role_keywords = ROLE_KEYWORDS.get(role, [])
    keyword_hits = [k for k in role_keywords if k in lowered]
    jd_hits = [k for k in extract_keywords_from_text(job_desc, limit=8) if k in lowered]
    relevance_hits = len(set(keyword_hits + jd_hits))
    if relevance_hits >= 3:
        breakdown["relevance"] = 2
        strengths.append("You used role-relevant language.")
    elif relevance_hits >= 1:
        breakdown["relevance"] = 1
        strengths.append("You included some relevant terms.")
    else:
        improvements.append("Use terminology closer to the role and job description.")

    if any(hint in lowered for hint in STAR_HINTS):
        breakdown["structure"] = 2
        strengths.append("Your answer shows STAR-style structure.")
    else:
        improvements.append("Structure the answer with Situation, Task, Action, and Result.")

    if any(w in lowered for w in STRONG_WORDS):
        breakdown["impact"] = 1
        strengths.append("You used action-oriented wording.")
    else:
        improvements.append("Use stronger action verbs like built, improved, implemented, or resolved.")

    if any(ch.isdigit() for ch in text):
        breakdown["clarity"] = 1
        strengths.append("You included measurable details.")
    else:
        improvements.append("Add a metric, number, or result where possible.")

    q_lower = question.lower()
    if "tell me about yourself" in q_lower:
        model_points = [
            "One-line background",
            "Relevant skills or coursework",
            "Recent project or internship",
            "Why this role fits your goals",
        ]
    elif any(token in q_lower for token in ["project", "time", "situation", "conflict", "mistake"]):
        model_points = [
            "Situation",
            "Your responsibility",
            "What you did",
            "Result + learning",
        ]
    elif any(token in q_lower for token in ["array", "linked list", "thread", "hash", "time complexity", "oop", "browser", "url"]):
        model_points = [
            "Clear definition",
            "Simple comparison",
            "Practical example",
            "When it is useful",
        ]
    else:
        model_points = [
            "Direct answer",
            "Reasoning",
            "Example",
            "Outcome",
        ]

    score = min(10, sum(breakdown.values()) + len(set(keyword_hits + jd_hits)) // 2)
    interviewer_note = (
        "Good response for a mock interview. "
        "To sound stronger, keep the answer specific and make the outcome measurable."
    )

    return Feedback(
        score=score,
        breakdown=breakdown,
        strengths=strengths[:3],
        improvements=list(dict.fromkeys(improvements))[:4],
        model_answer_points=model_points,
        interviewer_note=interviewer_note,
    )


def build_report() -> str:
    lines: List[str] = []
    lines.append(f"AI Interviewer Report for {st.session_state.candidate_name}")
    lines.append(f"Role: {st.session_state.role}")
    lines.append(f"Mode: {st.session_state.mode}")
    lines.append(f"Company/Target: {st.session_state.company}")
    if st.session_state.interview_started_at:
        lines.append(f"Started: {st.session_state.interview_started_at}")
    lines.append("")

    if st.session_state.feedback:
        avg_score = sum(f.score for f in st.session_state.feedback) / len(st.session_state.feedback)
        lines.append(f"Average Score: {avg_score:.1f}/10")
        lines.append("")

    for i, item in enumerate(st.session_state.answers, start=1):
        fb = st.session_state.feedback[i - 1] if i - 1 < len(st.session_state.feedback) else None
        lines.append(f"Q{i}. {item['question']}")
        lines.append(f"Answer: {item['answer']}")
        if fb:
            lines.append(f"Score: {fb.score}/10")
            lines.append(f"Strengths: {', '.join(fb.strengths) if fb.strengths else 'None'}")
            lines.append(f"Improvements: {', '.join(fb.improvements) if fb.improvements else 'None'}")
        lines.append("")

    return "\n".join(lines)


init_state()

st.markdown(
    """
<style>
    /* Dark Theme with Yellow & Orange Accents */
    .stApp {
        background: #000000;
        color: #f5f5f5;
    }
    section[data-testid="stSidebar"] {
        background: #111111;
        border-right: 1px solid #333333;
    }
    h1, h2, h3, h4 {
        color: #FFD700 !important; /* Gold/Yellow for Headings */
        font-family: 'Segoe UI', sans-serif;
    }
    .stButton > button {
        background: linear-gradient(135deg, #FFA500 0%, #FF8C00 100%) !important; /* Orange Gradient */
        color: #000000 !important;
        border-radius: 10px;
        border: none;
        font-weight: bold;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 15px rgba(255, 165, 0, 0.4);
    }
    .stTextArea textarea, .stTextInput input, .stSelectbox div, .stNumberInput input {
        background-color: #1a1a1a !important;
        color: #FFD700 !important; /* Yellow text for inputs */
        border: 1px solid #FF8C00 !important; /* Orange borders */
        border-radius: 10px !important;
    }
    .stTextArea textarea:focus, .stTextInput input:focus {
        border-color: #FFD700 !important;
        box-shadow: 0 0 5px rgba(255, 215, 0, 0.5) !important;
    }
    .block-container {
        padding-top: 1.5rem;
    }
    .small-muted {
        color: #bbbbbb;
        font-size: 0.92rem;
    }
    /* Customize progress bar to be orange */
    .stProgress > div > div > div > div {
        background-color: #FF8C00 !important;
    }
    /* Info and warning boxes */
    .stAlert {
        background-color: #1a1a1a !important;
        border-left: 5px solid #FFD700 !important;
        color: #f5f5f5 !important;
    }
</style>
""",
    unsafe_allow_html=True,
)

st.markdown("# 🎤 AI Interviewer Pro")
st.markdown(
    "<div class='small-muted' style='color: #FFD700;'>A realistic mock interview system with adaptive questions, answer scoring, and a downloadable interview report.</div>",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Interview setup")
    candidate_name = st.text_input("Your name", value=st.session_state.candidate_name)
    role = st.selectbox(
        "Target role",
        list(QUESTION_BANK.keys()),
        index=list(QUESTION_BANK.keys()).index(st.session_state.role),
    )
    mode = st.selectbox(
        "Interview type",
        ["General", "Technical", "Behavioral"],
        index=["General", "Technical", "Behavioral"].index(st.session_state.mode),
    )
    company = st.text_input("Target company", value=st.session_state.company)
    num_questions = st.slider("Number of questions", 3, 6, st.session_state.num_questions)
    job_desc = st.text_area(
        "Paste job description (optional)",
        value=st.session_state.job_desc,
        height=140,
        placeholder="Paste the job description here to make the interview more personalized...",
    )

    col_a, col_b = st.columns(2)
    with col_a:
        start = st.button("Start / Restart", type="primary", use_container_width=True)
    with col_b:
        end = st.button("Finish", use_container_width=True)

    st.divider()
    st.caption("Interview flow")
    st.write("1. Setup role and company")
    st.write("2. Answer one question at a time")
    st.write("3. Review score, strengths, and improvements")
    st.write("4. Download the final report")

if start:
    st.session_state.candidate_name = candidate_name.strip() or "Candidate"
    st.session_state.role = role
    st.session_state.mode = mode
    st.session_state.company = company.strip() or "Target Company"
    st.session_state.num_questions = num_questions
    st.session_state.job_desc = job_desc
    st.session_state.questions = pick_questions(role, mode, num_questions, job_desc)
    st.session_state.current_index = 0
    st.session_state.answers = []
    st.session_state.feedback = []
    st.session_state.started = True
    st.session_state.interview_started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state.last_answer_time = None
    st.rerun()

if end:
    st.session_state.started = False

m1, m2, m3, m4 = st.columns(4)
with m1:
    st.metric("Candidate", st.session_state.candidate_name)
with m2:
    st.metric("Role", st.session_state.role)
with m3:
    st.metric("Mode", st.session_state.mode)
with m4:
    st.metric("Questions", len(st.session_state.questions) if st.session_state.questions else st.session_state.num_questions)

st.divider()

if not st.session_state.started and not st.session_state.questions:
    st.info("Set up the interview from the sidebar and click **Start / Restart**.")
    st.stop()

if st.session_state.started and st.session_state.current_index < len(st.session_state.questions):
    card = st.session_state.questions[st.session_state.current_index]
    question_num = st.session_state.current_index + 1

    left, right = st.columns([2.2, 1])
    with left:
        st.subheader(f"Question {question_num} of {len(st.session_state.questions)}")
        st.markdown(f"**{card.question}**")
        st.caption(f"Category: {card.category} | Difficulty: {card.difficulty} | Tags: {', '.join(card.tags) if card.tags else 'General'}")
        st.write(f"Follow-up prompt: {card.follow_up}")

        answer = st.text_area(
            "Your answer",
            key=f"answer_{st.session_state.current_index}",
            height=220,
            placeholder="Use STAR if this is a behavioral question. Mention impact, examples, and what you learned.",
        )
        submit = st.button("Submit Answer", type="primary", use_container_width=True)

    with right:
        st.subheader("Interviewer note")
        st.info(
            "Answer like you are in a real interview: start directly, stay structured, and finish with an outcome or learning."
        )
        st.subheader("What this app checks")
        st.write("• Structure")
        st.write("• Relevance")
        st.write("• Detail")
        st.write("• Impact")
        st.write("• Clarity")

    if submit:
        if not answer.strip():
            st.warning("Please type an answer before submitting.")
        else:
            fb = score_answer(card.question, answer, st.session_state.role, st.session_state.job_desc)
            st.session_state.answers.append(
                {
                    "question": card.question,
                    "answer": answer.strip(),
                    "follow_up": card.follow_up,
                    "category": card.category,
                }
            )
            st.session_state.feedback.append(fb)
            st.session_state.last_answer_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            st.success(f"Score: {fb.score}/10")
            st.progress(fb.score / 10.0)

            fb_left, fb_right = st.columns(2)
            with fb_left:
                st.markdown("### Strengths")
                if fb.strengths:
                    for item in fb.strengths:
                        st.write(f"- {item}")
                else:
                    st.write("- Good attempt")
            with fb_right:
                st.markdown("### Improvements")
                if fb.improvements:
                    for item in fb.improvements:
                        st.write(f"- {item}")
                else:
                    st.write("- Keep the same structure and confidence")

            st.markdown("### Model answer structure")
            for item in fb.model_answer_points:
                st.write(f"- {item}")

            st.session_state.current_index += 1
            st.rerun()

else:
    st.success("Interview completed.")
    st.balloons()

    if st.session_state.feedback:
        total = sum(f.score for f in st.session_state.feedback)
        avg = total / len(st.session_state.feedback)
        st.metric("Average score", f"{avg:.1f}/10")
        st.progress(avg / 10.0)

        col1, col2 = st.columns(2)
        strengths_all: List[str] = []
        improvements_all: List[str] = []
        for fb in st.session_state.feedback:
            strengths_all.extend(fb.strengths)
            improvements_all.extend(fb.improvements)

        with col1:
            st.subheader("Common strengths")
            for item in list(dict.fromkeys(strengths_all))[:5]:
                st.write(f"- {item}")
        with col2:
            st.subheader("Main improvement areas")
            for item in list(dict.fromkeys(improvements_all))[:5]:
                st.write(f"- {item}")

        st.subheader("Answer review")
        for i, item in enumerate(st.session_state.answers, start=1):
            with st.expander(f"Q{i}: {item['question']}"):
                st.write(f"**Category:** {item['category']}")
                st.write(f"**Follow-up:** {item['follow_up']}")
                st.write(item["answer"])

        report_text = build_report()
        st.download_button(
            "Download interview report",
            data=report_text,
            file_name=f"ai_interviewer_report_{st.session_state.candidate_name.replace(' ', '_').lower()}.txt",
            mime="text/plain",
            use_container_width=True,
        )
    else:
        st.info("No answers have been submitted yet.")
