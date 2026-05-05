import streamlit as st
import google.generativeai as genai
import json
import re
import os
from datetime import datetime
from collections import defaultdict
from dotenv import load_dotenv

load_dotenv()

PRIMARY_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
FALLBACK_MODEL = "gemini-2.5-flash"

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LearnAI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* Hide default streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #111118;
    border-right: 1px solid rgba(255,255,255,0.07);
}
section[data-testid="stSidebar"] * { color: #c0c0d0 !important; }
section[data-testid="stSidebar"] .stRadio label { font-size: 14px !important; padding: 6px 0; }
section[data-testid="stSidebar"] .stRadio [data-testid="stMarkdownContainer"] p { font-size: 15px !important; }

/* Headings */
h1 { font-family: 'Manrope', sans-serif !important; font-size: 26px !important; font-weight: 800 !important; letter-spacing: -0.3px !important; }
h2 { font-family: 'Manrope', sans-serif !important; font-size: 20px !important; font-weight: 700 !important; }
h3 { font-family: 'Manrope', sans-serif !important; font-size: 16px !important; font-weight: 700 !important; }

/* Metric cards */
[data-testid="metric-container"] {
    background: #18181f;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 14px 18px !important;
}
[data-testid="metric-container"] label { font-size: 11px !important; letter-spacing: 0.5px; color: #666680 !important; text-transform: uppercase; }
[data-testid="metric-container"] [data-testid="stMetricValue"] { font-family: 'Manrope', sans-serif !important; font-size: 28px !important; }

/* Buttons */
.stButton > button {
    background: #7c6dfa !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    font-size: 14px !important;
    padding: 0.45rem 1.2rem !important;
    transition: all 0.15s !important;
}
.stButton > button:hover { background: #a594ff !important; }

/* Expander */
.streamlit-expanderHeader { background: #18181f !important; border-radius: 10px !important; border: 1px solid rgba(255,255,255,0.08) !important; font-family: 'Manrope', sans-serif !important; }
.streamlit-expanderContent { background: #111118 !important; border: 1px solid rgba(255,255,255,0.06) !important; border-radius: 0 0 10px 10px !important; }

/* Chat */
[data-testid="stChatMessage"] { border-radius: 12px !important; margin-bottom: 8px !important; }

/* Inputs */
.stTextInput > div > div, .stSelectbox > div > div, .stTextArea > div { border-radius: 8px !important; border-color: rgba(255,255,255,0.12) !important; background: #18181f !important; }

/* Info/success/warning boxes */
.stAlert { border-radius: 10px !important; }

/* Progress bar */
.stProgress > div > div { border-radius: 4px !important; }

/* Badge helper classes */
.badge { display:inline-block; padding:3px 10px; border-radius:20px; font-size:12px; font-weight:600; font-family:'Manrope',sans-serif; }
.badge-purple { background:rgba(124,109,250,0.18); color:#a594ff; }
.badge-green  { background:rgba(52,211,153,0.15); color:#34d399; }
.badge-amber  { background:rgba(251,191,36,0.15); color:#fbbf24; }
.badge-red    { background:rgba(248,113,113,0.15); color:#f87171; }
.badge-blue   { background:rgba(96,165,250,0.15); color:#60a5fa; }

/* Card helper */
.lcard { background:#18181f; border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 20px; margin-bottom:12px; }
.phase-header { font-family:'Manrope',sans-serif; font-weight:700; font-size:15px; color:#f0f0f5; }
.week-badge { background:#7c6dfa22; color:#a594ff; border-radius:6px; padding:2px 8px; font-size:11px; font-weight:700; font-family:'Manrope',sans-serif; }
.resource-why { font-size:12px; color:#888890; margin-top:4px; }
</style>
""", unsafe_allow_html=True)

# ── Session State ──────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "api_key": os.getenv("GEMINI_API_KEY", ""),
        "model": None,
        "user_id": "user_001",
        "chat_history": [],
        "current_plan": None,
        "quiz_questions": [],
        "quiz_answers": {},
        "quiz_result": None,
        "quiz_topic": "",
        "scores": defaultdict(list),
        "topics_completed": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()

# ── LLM helpers ───────────────────────────────────────────────────────────────
def get_model():
    if st.session_state.model is None:
        if not st.session_state.api_key:
            return None
        genai.configure(api_key=st.session_state.api_key)
        try:
            st.session_state.model = genai.GenerativeModel(PRIMARY_MODEL)
        except Exception:
            st.session_state.model = genai.GenerativeModel(FALLBACK_MODEL)
    return st.session_state.model

def llm_json(prompt: str) -> dict | None:
    model = get_model()
    if model is None:
        st.error("⚠️ Gemini API key missing. Add GEMINI_API_KEY in .env or enter it in sidebar.")
        return None
    try:
        resp = model.generate_content(prompt)
        text = resp.text.strip()
        text = re.sub(r"```(?:json)?\n?", "", text).strip().rstrip("```")
        return json.loads(text)
    except Exception as e:
        st.error(f"LLM error: {e}")
        return None

def generate_roadmap(goal, level, hours):
    return llm_json(f"""Create a detailed learning roadmap for someone who wants to become a {goal}.
Current level: {level}. Available time: {hours} hours/week.
Return ONLY valid JSON:
{{"title":"...","duration_weeks":<n>,"goal":"{goal}","phases":[{{"phase":1,"name":"...","weeks":"Week 1-N","topics":["t1"],"weekly_plan":[{{"week":1,"focus":"...","tasks":["t1"],"hours":<n>}}]}}],"skills_covered":["s1"],"prerequisites":["p1"]}}""")

def answer_doubt(question, context=""):
    ctx = f"Topic context: {context}\n" if context else ""
    return llm_json(f"""{ctx}You are an expert tutor. Answer this learning question clearly.
Question: {question}
Return ONLY valid JSON:
{{"answer":"...","example":"...","key_takeaway":"...","related_topics":["t1"],"difficulty_level":"beginner/intermediate/advanced"}}""")

def generate_mcq(topic, num, difficulty):
    return llm_json(f"""Generate {num} MCQ questions about "{topic}" at {difficulty} difficulty.
Return ONLY valid JSON:
{{"topic":"{topic}","difficulty":"{difficulty}","questions":[{{"id":1,"question":"...?","options":["A) ...","B) ...","C) ...","D) ..."],"correct_answer":"A","explanation":"..."}}]}}""")

def evaluate_answers(topic, questions, answers):
    pairs = [{"question": q["question"], "correct": q["correct_answer"], "user_answer": answers.get(i, ""), "options": q["options"]} for i, q in enumerate(questions)]
    return llm_json(f"""Evaluate MCQ answers for topic "{topic}".
Q&A: {json.dumps(pairs)}
Return ONLY valid JSON:
{{"score":<0-100>,"correct_count":<n>,"total":{len(questions)},"grade":"A/B/C/D/F","feedback":"...","weak_areas":["a1"],"strong_areas":["a1"],"question_results":[{{"id":1,"correct":true,"explanation":"..."}}],"recommendations":["r1"]}}""")

def recommend_content(topic, ctype="all"):
    return llm_json(f"""Recommend learning resources for "{topic}". Filter: {ctype}.
Return ONLY valid JSON:
{{"topic":"{topic}","resources":{{"youtube_channels":[{{"name":"...","url":"https://...","why":"..."}}],"articles":[{{"title":"...","url":"https://...","source":"...","why":"..."}}],"documentation":[{{"name":"...","url":"https://...","why":"..."}}],"courses":[{{"name":"...","platform":"...","url":"https://...","free":true}}]}},"learning_order":["step1"]}}""")

# ── Tracking ──────────────────────────────────────────────────────────────────
def save_score(topic, score, total):
    pct = round((score / total) * 100, 1) if total else 0
    st.session_state.scores[topic].append({"score": score, "total": total, "pct": pct, "ts": datetime.now().strftime("%Y-%m-%d %H:%M")})

def get_dashboard_data():
    all_scores = []
    for topic, entries in st.session_state.scores.items():
        for e in entries:
            all_scores.append({"topic": topic, **e})
    weak, strong = [], []
    for topic, entries in st.session_state.scores.items():
        avg = sum(e["pct"] for e in entries) / len(entries)
        (weak if avg < 60 else strong).append({"topic": topic, "avg": round(avg, 1)})
    overall = round(sum(e["pct"] for e in all_scores) / len(all_scores), 1) if all_scores else 0
    return all_scores, weak, strong, overall

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🧠 LearnAI")
    st.markdown("---")

    # API Key
    api_key = st.text_input("Gemini API Key", type="password", value=st.session_state.api_key, placeholder="AIza...")
    if api_key != st.session_state.api_key:
        st.session_state.api_key = api_key
        st.session_state.model = None

    st.session_state.user_id = st.text_input("User ID", value=st.session_state.user_id)

    st.markdown("---")
    st.markdown("<small style='color:#444'>Powered by Gemini Flash</small>", unsafe_allow_html=True)
    if st.session_state.api_key:
        st.markdown("<small style='color:#34d399'>✓ API key set</small>", unsafe_allow_html=True)
    else:
        st.markdown("<small style='color:#f87171'>✗ No API key</small>", unsafe_allow_html=True)

page = st.radio(
    "Navigation",
    ["📊 Dashboard", "🗺️ Roadmap", "💬 AI Tutor", "📝 Quiz", "📚 Resources"],
    horizontal=True,
    label_visibility="collapsed",
)

# ── Dashboard ─────────────────────────────────────────────────────────────────
if page == "📊 Dashboard":
    st.title("Dashboard")
    st.caption("Track your learning progress and performance")

    all_scores, weak, strong, overall = get_dashboard_data()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tests Taken", len(all_scores))
    c2.metric("Avg Score", f"{overall}%")
    c3.metric("Topics Done", len(st.session_state.topics_completed))
    c4.metric("Weak Areas", len(weak))

    st.markdown("---")
    col1, col2 = st.columns([3, 2])

    with col1:
        st.subheader("Score History")
        if all_scores:
            for s in reversed(all_scores[-10:]):
                pct = s["pct"]
                color = "#34d399" if pct >= 80 else "#fbbf24" if pct >= 60 else "#f87171"
                st.markdown(f"""
                <div class="lcard" style="display:flex;justify-content:space-between;align-items:center;padding:12px 16px;">
                  <div>
                    <div style="font-weight:500;font-size:14px">{s['topic']}</div>
                    <div style="font-size:12px;color:#666680">{s['ts']}</div>
                  </div>
                  <div style="text-align:right">
                    <div style="font-size:18px;font-weight:700;color:{color}">{pct}%</div>
                    <div style="font-size:12px;color:#666680">{s['score']}/{s['total']}</div>
                  </div>
                </div>""", unsafe_allow_html=True)
        else:
            st.info("No scores yet. Take a quiz to start tracking!")

    with col2:
        st.subheader("Weak Topics")
        if weak:
            for w in sorted(weak, key=lambda x: x["avg"]):
                st.markdown(f"**{w['topic']}** — `{w['avg']}%`")
                st.progress(int(w["avg"]) / 100)
        else:
            st.success("No weak topics yet!")

        st.subheader("Strong Topics")
        if strong:
            for s in sorted(strong, key=lambda x: x["avg"], reverse=True):
                st.markdown(f"**{s['topic']}** — `{s['avg']}%`")
                st.progress(int(s["avg"]) / 100)
        else:
            st.info("Complete some quizzes to see strong topics.")

    if st.session_state.topics_completed:
        st.subheader("Completed Topics")
        cols = st.columns(4)
        for i, t in enumerate(st.session_state.topics_completed):
            cols[i % 4].markdown(f'<span class="badge badge-green">✓ {t}</span>', unsafe_allow_html=True)

# ── Roadmap ───────────────────────────────────────────────────────────────────
elif page == "🗺️ Roadmap":
    st.title("Learning Roadmap")
    st.caption("Generate a personalized weekly study plan")

    with st.form("plan_form"):
        c1, c2, c3 = st.columns([3, 1, 1])
        goal = c1.text_input("Career Goal", placeholder="e.g. ML Engineer, Full-Stack Developer, Data Analyst")
        level = c2.selectbox("Current Level", ["beginner", "intermediate", "advanced"])
        hours = c3.number_input("Hrs/Week", min_value=1, max_value=40, value=10)
        submitted = st.form_submit_button("🗺️ Generate Roadmap", use_container_width=True)

    if submitted and goal:
        with st.spinner("Generating your personalized roadmap..."):
            plan = generate_roadmap(goal, level, hours)
            if plan:
                st.session_state.current_plan = plan

    plan = st.session_state.current_plan
    if plan:
        st.markdown("---")
        col1, col2 = st.columns([4, 1])
        col1.markdown(f"## {plan.get('title', 'Your Roadmap')}")
        col2.markdown(f'<span class="badge badge-purple">{plan.get("duration_weeks", "?")} weeks</span>', unsafe_allow_html=True)

        if plan.get("skills_covered"):
            st.markdown(" ".join(f'<span class="badge badge-blue">{s}</span>' for s in plan["skills_covered"]), unsafe_allow_html=True)

        if plan.get("prerequisites"):
            st.info("**Prerequisites:** " + ", ".join(plan["prerequisites"]))

        st.markdown("---")
        for ph in plan.get("phases", []):
            with st.expander(f"Phase {ph['phase']}: {ph['name']}  ({ph.get('weeks', '')})", expanded=ph["phase"] == 1):
                topics = ph.get("topics", [])
                if topics:
                    st.markdown(" ".join(f'<span class="badge badge-amber">{t}</span>' for t in topics), unsafe_allow_html=True)
                    st.markdown("")

                for w in ph.get("weekly_plan", []):
                    st.markdown(f"""
                    <div class="lcard">
                      <div style="display:flex;gap:10px;align-items:flex-start">
                        <span class="week-badge">Week {w['week']}</span>
                        <div style="flex:1">
                          <div style="font-weight:600;font-size:14px;margin-bottom:6px">{w['focus']}</div>
                          {''.join(f'<div style="font-size:13px;color:#9090a8;padding:2px 0">→ {t}</div>' for t in w.get('tasks', []))}
                        </div>
                        <span class="badge badge-amber">{w.get('hours', '?')}h</span>
                      </div>
                    </div>""", unsafe_allow_html=True)

                if st.button(f"✓ Mark Phase {ph['phase']} Complete", key=f"done_{ph['phase']}"):
                    for t in ph.get("topics", []):
                        if t not in st.session_state.topics_completed:
                            st.session_state.topics_completed.append(t)
                    st.success(f"Phase {ph['phase']} marked complete!")

# ── AI Tutor ──────────────────────────────────────────────────────────────────
elif page == "💬 AI Tutor":
    st.title("AI Tutor")
    st.caption("Ask any learning doubt — get structured, context-aware answers")

    col1, col2 = st.columns([3, 1])

    with col2:
        st.subheader("Settings")
        topic_ctx = st.text_area("Topic Context", placeholder="e.g. We are studying Python basics, chapter 3 on functions", height=100)
        st.markdown("**Quick Prompts**")
        quick = ["Explain backpropagation", "What is overfitting?", "LSTM vs GRU", "Attention mechanism", "Gradient descent", "What is RAG?"]
        for q in quick:
            if st.button(q, key=f"qp_{q}", use_container_width=True):
                st.session_state.chat_history.append({"role": "user", "content": q})
                with st.spinner("Thinking..."):
                    result = answer_doubt(q, topic_ctx)
                if result:
                    reply = result.get("answer", "")
                    if result.get("example"): reply += f"\n\n**Example:**\n```\n{result['example']}\n```"
                    if result.get("key_takeaway"): reply += f"\n\n💡 **Key takeaway:** {result['key_takeaway']}"
                    if result.get("related_topics"): reply += f"\n\n**Related:** {', '.join(result['related_topics'])}"
                    st.session_state.chat_history.append({"role": "assistant", "content": reply})
                st.rerun()

    with col1:
        # Display chat history
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        # Chat input
        if prompt := st.chat_input("Ask a doubt, concept, or explain X with example..."):
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    result = answer_doubt(prompt, topic_ctx)
                if result:
                    reply = result.get("answer", "")
                    if result.get("example"): reply += f"\n\n**Example:**\n```\n{result['example']}\n```"
                    if result.get("key_takeaway"): reply += f"\n\n💡 **Key takeaway:** {result['key_takeaway']}"
                    if result.get("related_topics"): reply += f"\n\n**Related:** {', '.join(result['related_topics'])}"
                    st.markdown(reply)
                    st.session_state.chat_history.append({"role": "assistant", "content": reply})

        if st.session_state.chat_history:
            if st.button("🗑️ Clear Chat"):
                st.session_state.chat_history = []
                st.rerun()

# ── Quiz ──────────────────────────────────────────────────────────────────────
elif page == "📝 Quiz":
    st.title("Quiz & Evaluation")
    st.caption("Test your knowledge with AI-generated MCQs")

    tab1, tab2, tab3 = st.tabs(["⚙️ Setup", "📝 Take Quiz", "📊 Results"])

    with tab1:
        with st.form("quiz_form"):
            c1, c2, c3 = st.columns([3, 1, 1])
            topic = c1.text_input("Topic", placeholder="e.g. Python Basics, Neural Networks, SQL...")
            num_q = c2.number_input("Questions", min_value=3, max_value=10, value=5)
            diff = c3.selectbox("Difficulty", ["easy", "medium", "hard"])
            gen = st.form_submit_button("🎲 Generate Quiz", use_container_width=True)

        if gen and topic:
            with st.spinner(f"Generating {num_q} questions on {topic}..."):
                result = generate_mcq(topic, num_q, diff)
                if result and result.get("questions"):
                    st.session_state.quiz_questions = result["questions"]
                    st.session_state.quiz_answers = {}
                    st.session_state.quiz_result = None
                    st.session_state.quiz_topic = topic
                    st.success(f"✓ {len(result['questions'])} questions generated! Go to 'Take Quiz' tab.")

    with tab2:
        questions = st.session_state.quiz_questions
        if not questions:
            st.info("Generate a quiz in the Setup tab first.")
        else:
            st.markdown(f"**Topic:** {st.session_state.quiz_topic} &nbsp; **Questions:** {len(questions)}")
            st.markdown("---")

            for i, q in enumerate(questions):
                answered = i in st.session_state.quiz_answers
                status = "✓" if answered else f"{i+1}"
                with st.expander(f"Q{status}. {q['question'][:70]}{'...' if len(q['question']) > 70 else ''}", expanded=not answered):
                    st.markdown(f"**{q['question']}**")
                    options = q.get("options", [])
                    opt_labels = [o[3:] if len(o) > 3 and o[1] == ")" else o for o in options]
                    opt_keys = [o[0] for o in options]

                    chosen = st.radio("Select your answer:", opt_labels, key=f"q_{i}", index=None, label_visibility="collapsed")
                    if chosen is not None:
                        idx = opt_labels.index(chosen)
                        st.session_state.quiz_answers[i] = opt_keys[idx]

            answered_count = len(st.session_state.quiz_answers)
            st.markdown(f"**Progress:** {answered_count}/{len(questions)} answered")
            st.progress(answered_count / len(questions))

            if answered_count == len(questions):
                if st.button("🚀 Submit Quiz", use_container_width=True):
                    with st.spinner("Evaluating your answers..."):
                        answers_list = {i: st.session_state.quiz_answers.get(i, "") for i in range(len(questions))}
                        result = evaluate_answers(st.session_state.quiz_topic, questions, answers_list)
                        if result:
                            st.session_state.quiz_result = result
                            save_score(st.session_state.quiz_topic, result.get("correct_count", 0), result.get("total", len(questions)))
                            st.success("Quiz submitted! Check the Results tab.")

    with tab3:
        result = st.session_state.quiz_result
        if not result:
            st.info("Submit a quiz to see results here.")
        else:
            grade = result.get("grade", "?")
            score = result.get("score", 0)
            grade_color = {"A": "green", "B": "blue", "C": "orange", "D": "orange", "F": "red"}.get(grade, "gray")

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Score", f"{score}%")
            c2.metric("Correct", f"{result.get('correct_count', 0)}/{result.get('total', 0)}")
            c3.metric("Grade", grade)
            c4.metric("Topic", st.session_state.quiz_topic)

            st.markdown("---")
            col1, col2 = st.columns([3, 2])

            with col1:
                st.subheader("Feedback")
                st.markdown(result.get("feedback", ""))

                st.subheader("Question Breakdown")
                for i, (q, qr) in enumerate(zip(st.session_state.quiz_questions, result.get("question_results", []))):
                    icon = "✅" if qr.get("correct") else "❌"
                    with st.expander(f"{icon} Q{i+1}: {q['question'][:60]}..."):
                        user_ans = st.session_state.quiz_answers.get(i, "?")
                        correct_ans = q.get("correct_answer", "?")
                        st.markdown(f"**Your answer:** `{user_ans}` &nbsp; **Correct:** `{correct_ans}`")
                        st.caption(qr.get("explanation", ""))

            with col2:
                st.subheader("Weak Areas")
                for a in result.get("weak_areas", []):
                    st.markdown(f'<span class="badge badge-red">⚠ {a}</span>', unsafe_allow_html=True)

                st.subheader("Strong Areas")
                for a in result.get("strong_areas", []):
                    st.markdown(f'<span class="badge badge-green">✓ {a}</span>', unsafe_allow_html=True)

                st.subheader("Recommendations")
                for r in result.get("recommendations", []):
                    st.markdown(f"→ {r}")

                if st.button("🔄 Take Another Quiz"):
                    st.session_state.quiz_questions = []
                    st.session_state.quiz_result = None
                    st.rerun()

# ── Resources ─────────────────────────────────────────────────────────────────
elif page == "📚 Resources":
    st.title("Learning Resources")
    st.caption("Get AI-curated materials for any topic")

    col1, col2, col3 = st.columns([4, 2, 1])
    topic = col1.text_input("Topic", placeholder="e.g. Transformers, React Hooks, Docker, SQL...")
    ctype = col2.selectbox("Filter", ["all", "videos", "articles", "docs", "courses"])
    search = col3.button("Search", use_container_width=True)

    if search and topic:
        with st.spinner(f"Finding resources for {topic}..."):
            data = recommend_content(topic, ctype)

        if data:
            st.markdown("---")
            if data.get("learning_order"):
                st.subheader("📋 Recommended Learning Order")
                for i, step in enumerate(data["learning_order"], 1):
                    st.markdown(f"**{i}.** {step}")
                st.markdown("---")

            resources = data.get("resources", {})

            cat_config = {
                "youtube_channels": ("▶ YouTube Channels", "badge-red", "#ef444422"),
                "articles": ("◉ Articles", "badge-blue", "#3b82f622"),
                "documentation": ("◎ Documentation", "badge-purple", "#8b5cf622"),
                "courses": ("◈ Courses", "badge-amber", "#f59e0b22"),
            }

            for cat, (label, badge_cls, bg) in cat_config.items():
                items = resources.get(cat, [])
                if not items:
                    continue
                st.subheader(label)
                cols = st.columns(min(len(items), 2))
                for i, item in enumerate(items):
                    with cols[i % 2]:
                        name = item.get("name") or item.get("title", "Resource")
                        url = item.get("url", "#")
                        why = item.get("why", "")
                        source = item.get("source") or item.get("platform", "")
                        free = item.get("free")

                        free_badge = ""
                        if free is not None:
                            free_badge = '<span class="badge badge-green">Free</span>' if free else '<span class="badge badge-amber">Paid</span>'

                        st.markdown(f"""
                        <div class="lcard" style="background:{bg}">
                          <div style="font-weight:600;font-size:14px;margin-bottom:4px">{name}</div>
                          {"<div style='font-size:12px;color:#888;margin-bottom:4px'>" + source + "</div>" if source else ""}
                          <a href="{url}" target="_blank" style="font-size:12px;color:#a594ff;word-break:break-all">{url}</a>
                          {"<div class='resource-why'>" + why + "</div>" if why else ""}
                          {free_badge}
                        </div>""", unsafe_allow_html=True)
                st.markdown("")
