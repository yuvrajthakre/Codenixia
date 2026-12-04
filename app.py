import re
import uuid
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from src.database import (
    get_chat_analytics,
    get_dashboard_stats,
    init_db,
    list_activities,
    list_knowledge_documents,
    list_leads,
)
from src.leads import create_lead, update_lead_status
from src.chatbot import (
    CONTACT_CTA_MESSAGE,
    answer_question,
    should_show_contact_cta,
)
from src.config import settings
from src.course_catalog import COURSES, COMPANY_INFO, find_course_name, get_course_names
from src.knowledge_base import (
    BUILTIN_SOURCE_ID,
    KnowledgeIndexingError,
    delete_knowledge_source,
    get_vector_index_status,
    ingest_uploaded_document,
    reindex_knowledge_source,
)

TIME_ZONES = {
    "India (IST)": "Asia/Kolkata",
    "US Eastern (EST/EDT)": "America/New_York",
    "US Central (CST/CDT)": "America/Chicago",
    "US Mountain (MST/MDT)": "America/Denver",
    "US Pacific (PST/PDT)": "America/Los_Angeles",
    "UTC": "UTC",
}

PAGE_ICONS = {
    "Home": "home",
    "Course Details": "school",
    "AI Assistant": "forum",
    "Get in Touch": "mail",
    "Admin Dashboard": "dashboard",
    "About": "info",
}


def display_local_time(value, timezone_name):
    """Convert a UTC timestamp string from the database to the selected zone."""
    import pandas as pd

    if not value:
        return ""
    timestamp = pd.to_datetime(value, utc=True, errors="coerce")
    if pd.isna(timestamp):
        return value
    return timestamp.tz_convert(timezone_name).strftime("%Y-%m-%d %H:%M:%S %Z")


def navigate_to(page, interest=None):
    st.session_state["main_navigation"] = page
    st.session_state["pending_navigation"] = page
    st.query_params["page"] = page
    st.session_state["last_query_page"] = page
    if interest:
        st.session_state["lead_interest"] = interest


def navigate_from_menu(page):
    navigate_to(page)
    if st.session_state.get("mobile_navigation_menu"):
        st.session_state["mobile_navigation_menu"] = False


def activate_navigation_page(page):
    st.session_state["main_navigation"] = page
    st.session_state["last_query_page"] = page


def navigate_to_course(course):
    st.session_state["public_course_selection"] = course
    st.session_state["main_navigation"] = "Course Details"
    st.session_state["pending_navigation"] = "Course Details"
    st.query_params["page"] = "Course Details"
    st.session_state["last_query_page"] = "Course Details"


def navigate_to_contact(course=None):
    navigate_to("Get in Touch", course)
    st.session_state["lead_source"] = "Chatbot"


def render_chat_response(message, message_key):
    st.markdown(message["content"])
    if message.get("show_contact_cta"):
        st.markdown(CONTACT_CTA_MESSAGE)
        st.button(
            "Get in Touch",
            key=f"chat_get_in_touch_{message_key}",
            type="primary",
            on_click=navigate_to_contact,
            args=(message.get("course"),),
            width="stretch",
        )


EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE_PATTERN = re.compile(r"^\d{10}$")

st.set_page_config(page_title="Codenixia AI Technology Institute", page_icon="🤖", layout="wide")
init_db()

institute_styles = (Path(__file__).parent / "assets" / "institute.css").read_text(
    encoding="utf-8"
)
st.html(f"""
<style>{institute_styles}</style>
<div class="institute-atmosphere" aria-hidden="true">
    <svg class="institute-network" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice">
        <g>
            <path d="M40 190 190 115 320 205 470 120 625 210 790 120 950 205 1110 115 1370 205" />
            <path d="M75 515 230 420 385 530 555 415 720 525 885 420 1050 530 1220 420 1390 510" />
            <path d="M190 115 230 420M320 205 385 530M470 120 555 415M625 210 720 525M790 120 885 420M950 205 1050 530M1110 115 1220 420" />
            <path d="M40 190 75 515M1370 205 1390 510M385 530 465 765 720 690 885 760 1050 530M720 525 720 690" />
        </g>
        <g>
            <circle cx="40" cy="190" r="3" /><circle cx="190" cy="115" r="4" />
            <circle cx="320" cy="205" r="3" /><circle cx="470" cy="120" r="3" />
            <circle cx="625" cy="210" r="4" /><circle cx="790" cy="120" r="3" />
            <circle cx="950" cy="205" r="4" /><circle cx="1110" cy="115" r="3" />
            <circle cx="1370" cy="205" r="4" /><circle cx="75" cy="515" r="3" />
            <circle cx="230" cy="420" r="4" /><circle cx="385" cy="530" r="3" />
            <circle cx="555" cy="415" r="4" /><circle cx="720" cy="525" r="3" />
            <circle cx="885" cy="420" r="4" /><circle cx="1050" cy="530" r="3" />
            <circle cx="1220" cy="420" r="4" /><circle cx="1390" cy="510" r="3" />
            <circle cx="465" cy="765" r="3" /><circle cx="720" cy="690" r="4" />
            <circle cx="885" cy="760" r="3" />
        </g>
    </svg>
    <span class="institute-symbol institute-symbol--python">PYTHON</span>
    <span class="institute-symbol institute-symbol--ai">AI · ML</span>
    <span class="institute-symbol institute-symbol--sql">SQL · JAVA</span>
    <span class="institute-symbol institute-symbol--web">HTML · CSS · JS</span>
</div>
""")

st.markdown("""
<style>
div[data-testid="stButton"] button,
div[data-testid="stFormSubmitButton"] button,
div[data-testid="stChatInput"] button {
    position: relative;
    transition: transform 160ms ease, box-shadow 160ms ease;
}

div[data-testid="stButton"] button:active,
div[data-testid="stFormSubmitButton"] button:active,
div[data-testid="stChatInput"] button:active {
    transform: scale(0.98);
    box-shadow: 0 2px 8px rgba(37, 99, 235, 0.28);
}

div[data-testid="stButton"] button:focus-visible,
div[data-testid="stFormSubmitButton"] button:focus-visible,
div[data-testid="stChatInput"] button:focus-visible {
    outline: 3px solid rgba(37, 99, 235, 0.5);
    outline-offset: 3px;
}

@media (prefers-reduced-motion: reduce) {
    div[data-testid="stButton"] button,
    div[data-testid="stFormSubmitButton"] button,
    div[data-testid="stChatInput"] button,
    div[data-testid="stButton"] button:active,
    div[data-testid="stFormSubmitButton"] button:active,
    div[data-testid="stChatInput"] button:active {
        transition: none;
    }

    div[data-testid="stButton"] button:active,
    div[data-testid="stFormSubmitButton"] button:active,
    div[data-testid="stChatInput"] button:active {
        transform: none;
        box-shadow: none;
    }
}

/* Theme-aware, high-contrast Streamlit metric cards */
div[data-testid="stMetric"] {
    background: var(--secondary-background-color);
    border: 1px solid rgba(128, 128, 128, 0.28);
    border-radius: 12px;
    padding: 18px 20px;
    min-height: 112px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    position: relative;
    transition: transform 180ms ease, box-shadow 180ms ease;
}

.admin-dashboard-metrics {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 1rem;
    width: 100%;
}

.admin-dashboard-metric {
    box-sizing: border-box;
    display: flex;
    width: 100%;
    height: 112px;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 18px 20px;
    overflow: hidden;
    border: 1px solid rgba(128, 128, 128, 0.28);
    border-radius: 12px;
    background: var(--secondary-background-color);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    text-align: center;
    transition: transform 180ms ease, box-shadow 180ms ease;
}

.admin-dashboard-metric:hover {
    transform: scale(1.04);
    z-index: 1;
    box-shadow: 0 10px 24px rgba(37, 99, 235, 0.18);
}

.admin-dashboard-metric-label {
    color: var(--text-color);
    opacity: 0.88;
    font-size: 0.95rem;
    font-weight: 600;
    line-height: 1.3;
}

.admin-dashboard-metric-value {
    color: var(--text-color);
    font-size: 2rem;
    font-weight: 750;
    line-height: 1.2;
}

@media (max-width: 900px) {
    .admin-dashboard-metrics {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 480px) {
    .admin-dashboard-metrics {
        grid-template-columns: minmax(0, 1fr);
    }
}

@media (prefers-reduced-motion: reduce) {
    .admin-dashboard-metric {
        transition: none;
    }

    .admin-dashboard-metric:hover {
        transform: none;
    }
}

div[data-testid="stMetricLabel"] p {
    color: var(--text-color) !important;
    opacity: 0.88 !important;
    font-size: 0.95rem !important;
    font-weight: 600 !important;
}

div[data-testid="stMetricValue"] {
    color: var(--text-color) !important;
    font-size: 2rem !important;
    font-weight: 750 !important;
}

div[data-testid="stMetricDelta"] {
    color: var(--text-color) !important;
}

/* Improve table readability in dark and light themes */
div[data-testid="stDataFrame"] {
    border: 1px solid rgba(128, 128, 128, 0.25);
    border-radius: 10px;
}

.small-muted {
    color: var(--text-color);
    opacity: 0.72;
    font-size: 0.9rem;
}
</style>
""", unsafe_allow_html=True)

page_options = [
    "Home",
    "Course Details",
    "AI Assistant",
    "Get in Touch",
    "Admin Dashboard",
    "About",
]
requested_page = st.query_params.get("page")
previous_page = st.session_state.get("last_rendered_page")
previous_route = st.session_state.get("last_query_page")
if requested_page in page_options and requested_page != previous_page:
    st.session_state["main_navigation"] = requested_page
elif (
    requested_page is None
    and previous_route in page_options
    and previous_route != "Home"
    and previous_page == previous_route
):
    st.session_state["main_navigation"] = "Home"

requested_interest = st.query_params.get("interest", "")
requested_source = st.query_params.get("source", "")
prefill_token = f"{requested_source}:{requested_interest}"
if (
    requested_source == "chatbot"
    and requested_interest in get_course_names()
    and st.session_state.get("lead_prefill_token") != prefill_token
):
    st.session_state["lead_interest"] = requested_interest
    st.session_state["lead_source"] = "Chatbot"
    st.session_state["lead_prefill_token"] = prefill_token

st.session_state.setdefault("main_navigation", "Home")

navigation_pages = [
    st.Page(
        lambda: None,
        title="Home",
        icon=":material/home:",
        url_path="home",
    ),
    st.Page(
        lambda: None,
        title="Course Details",
        icon=":material/school:",
        url_path="course-details",
    ),
    st.Page(
        lambda: None,
        title="AI Assistant",
        icon=":material/forum:",
        url_path="ai-assistant",
    ),
    st.Page(
        lambda: None,
        title="Get in Touch",
        icon=":material/mail:",
        url_path="get-in-touch",
    ),
    st.Page(
        lambda: None,
        title="Admin Dashboard",
        icon=":material/dashboard:",
        url_path="admin-dashboard",
    ),
    st.Page(
        lambda: None,
        title="About",
        icon=":material/info:",
        url_path="about",
    ),
]
selected_navigation_page = st.navigation(navigation_pages, position="sidebar")
selected_navigation_page.run()

pending_navigation = st.session_state.pop("pending_navigation", None)
if pending_navigation in page_options:
    page = pending_navigation
    st.session_state["main_navigation"] = page
else:
    page = selected_navigation_page.title
    st.session_state["main_navigation"] = page

navigation_changed = previous_page is not None and previous_page != page
st.session_state["last_rendered_page"] = page

if navigation_changed and st.query_params.get("page") != page:
    st.query_params["page"] = page
st.session_state["last_query_page"] = st.query_params.get("page")

if page == "Home":
    st.markdown("""
    <section class="institute-hero">
        <div class="hero-copy">
            <div class="hero-eyebrow">Learn · Build · Innovate</div>
            <h1 class="hero-title">
                <span class="hero-brand-name">Codenixia</span>
                <span class="hero-institute-name">AI Technology Institute</span>
            </h1>
            <p class="hero-subheadline">Build Your Future with Industry-Ready Skills</p>
            <p class="hero-subtitle">Learn. Build. Innovate. Get Industry Experience Through Professional Training and Internship Programs.</p>
            <div class="hero-proof">
                <span>Practical learning</span>
                <span>Live project experience</span>
                <span>Career-focused programs</span>
            </div>
        </div>
        <div class="hero-visual" aria-hidden="true">
            <div class="hero-orbit"></div>
            <div class="code-card">
                <div class="code-window-top"><i></i><i></i><i></i><span class="code-window-label">learning_path.py</span></div>
                <div class="code-lines">
                    <div><span class="code-purple">class</span> <span class="code-blue">YourNextChapter</span>:</div>
                    <div class="indent"><span class="code-purple">skills</span> = <span class="code-green">"industry-ready"</span></div>
                    <div class="indent"><span class="code-purple">experience</span> = <span class="code-green">"hands-on"</span></div>
                    <div class="indent"><span class="code-blue">build</span>(<span class="code-green">"your future"</span>)</div>
                </div>
            </div>
            <div class="hero-orbit-label">✦ Learn by building</div>
        </div>
    </section>
    """, unsafe_allow_html=True)

    st.write("")
    explore_col, internship_col, _ = st.columns([1.25, 1.45, 5])
    explore_col.button(
        "Explore courses",
        type="primary",
        icon=":material/school:",
        key="home_explore_courses",
        on_click=navigate_to,
        args=("AI Assistant",),
    )
    internship_col.button(
        "Apply for internship",
        icon=":material/rocket_launch:",
        key="home_apply_internship",
        on_click=navigate_to,
        args=("Get in Touch", "Internship"),
    )

    st.markdown("""
    <h2 class="pathways-heading">Turn what you learn into what you can do</h2>
    <p class="pathways-copy">Build practical skills with guided learning, real projects, and career-focused support.</p>
    <div class="pathways-grid">
        <article class="pathway-card">
            <div class="pathway-icon">&lt;/&gt;</div>
            <h3 class="pathway-title">Technical courses</h3>
            <p class="pathway-description">Develop foundations in programming, AI, data, and modern web technologies.</p>
        </article>
        <article class="pathway-card">
            <div class="pathway-icon">01</div>
            <h3 class="pathway-title">Internship programs</h3>
            <p class="pathway-description">Build experience through structured internships and industrial training.</p>
        </article>
        <article class="pathway-card">
            <div class="pathway-icon">{ }</div>
            <h3 class="pathway-title">Live projects</h3>
            <p class="pathway-description">Apply your skills to practical projects and learn through doing.</p>
        </article>
        <article class="pathway-card">
            <div class="pathway-icon">↗</div>
            <h3 class="pathway-title">Career development</h3>
            <p class="pathway-description">Prepare for your next step with job-oriented learning and guidance.</p>
        </article>
    </div>
    <p class="home-footer">Professional IT training · Practical learning · Industry experience</p>
    """, unsafe_allow_html=True)

    st.divider()
    st.subheader("Explore our courses")
    st.write("Compare course levels, durations, fees, and career paths.")
    course_names = get_course_names()
    for start in range(0, len(course_names), 3):
        course_columns = st.columns(3)
        for column, course_name in zip(
            course_columns, course_names[start : start + 3]
        ):
            course = COURSES[course_name]
            with column:
                with st.container(border=True):
                    st.markdown(f"### {course_name}")
                    st.caption(f"{course['level']} · {course['duration']}")
                    st.write(f"**Fees:** {course['fees']}")
                    st.button(
                        "View course details",
                        key=f"home_course_details_{course_name}",
                        on_click=navigate_to_course,
                        args=(course_name,),
                        width="stretch",
                    )

elif page == "Course Details":
    st.title("Course Details")
    st.write("Explore the curriculum and outcomes for each Codenixia course.")
    selected_course = st.selectbox(
        "Select a course",
        get_course_names(),
        key="public_course_selection",
    )
    course = COURSES[selected_course]

    level_col, duration_col, fees_col = st.columns(3)
    level_col.metric("Level", course["level"])
    duration_col.metric("Duration", course["duration"])
    fees_col.metric("Course fees", course["fees"])

    st.subheader("Course syllabus")
    for index, module in enumerate(course["syllabus"], start=1):
        st.markdown(f"{index}. {module}")

    st.subheader("Career paths")
    career_columns = st.columns(2)
    for index, career in enumerate(course["career"]):
        career_columns[index % 2].markdown(f"- {career}")

    st.subheader("Learning experience")
    for highlight in COMPANY_INFO["highlights"]:
        st.markdown(f"- {highlight}")
    st.caption(
        f"Available modes: {', '.join(COMPANY_INFO['training_modes'])}. "
        "Fees and course information reflect the currently provided catalog."
    )

    enquiry_col, assistant_col = st.columns(2)
    enquiry_col.button(
        f"Enquire about {selected_course}",
        type="primary",
        key="course_detail_enquiry",
        on_click=navigate_to,
        args=("Get in Touch", selected_course),
        width="stretch",
    )
    assistant_col.button(
        "Ask the course assistant",
        key="course_detail_assistant",
        on_click=navigate_to,
        args=("AI Assistant",),
        width="stretch",
    )

elif page == "AI Assistant":
    st.title("Codenixia AI Course Assistant")
    st.write("Ask questions about our courses, services, programs, or request a callback.")
    llm_key = (
        settings.gemini_api_key
        if settings.llm_provider == "gemini"
        else settings.openai_api_key
    )
    if not llm_key:
        st.info(
            f"Grounded course lookup is available. Add the configured "
            f"{settings.llm_provider.upper()} API key to enable generated responses."
        )
    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = uuid.uuid4().hex
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Hello! I can help with course details, fees, duration, and syllabus. "
                    "What would you like to know?"
                ),
            }
        ]
    for index, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant":
                render_chat_response(msg, index)
            else:
                st.markdown(msg["content"])
    prompt = st.chat_input("Ask a question...")
    if prompt:
        st.session_state.messages.append({"role":"user","content":prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = answer_question(
                    prompt,
                    st.session_state.messages[:-1],
                    st.session_state.conversation_id,
                )
                assistant_message = {
                    "role": "assistant",
                    "content": response,
                    "show_contact_cta": should_show_contact_cta(prompt, response),
                    "course": find_course_name(prompt),
                }
                st.session_state.messages.append(assistant_message)
                render_chat_response(
                    assistant_message, len(st.session_state.messages) - 1
                )

elif page == "Get in Touch":
    st.title("Let's connect")
    st.write("Share your details and our team can follow up with you.")
    with st.form("lead_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Full name *")
        email = c2.text_input("Email address *")
        phone = c1.text_input("Phone number *")
        organization_choice = c2.selectbox(
            "Organization",
            ["Select organization", "Codenixia Pune", "Codenixia Bangalore"],
        )
        organization = "" if organization_choice == "Select organization" else organization_choice
        interest_options = [
            "General Enquiry",
            *get_course_names(),
            "AI / LLM",
            "Automation",
            "Python",
            "Internship",
            "Other",
        ]
        interest = st.selectbox(
            "What are you interested in?",
            interest_options,
            index=0,
            key="lead_interest",
        )
        category_options = [
            "Not specified",
            "Data & Analytics",
            "AI & Machine Learning",
            "Cloud & DevOps",
            "Cybersecurity",
            "Linux & Infrastructure",
        ]
        category_defaults = {
            "Data Science": "Data & Analytics",
            "Data Analytics": "Data & Analytics",
            "AI/ML": "AI & Machine Learning",
            "Cloud": "Cloud & DevOps",
            "DevOps": "Cloud & DevOps",
            "Cybersecurity": "Cybersecurity",
            "Linux": "Linux & Infrastructure",
        }
        default_category = category_defaults.get(interest, "Not specified")
        course_category = st.selectbox(
            "Course category",
            category_options,
            index=category_options.index(default_category),
        )
        preferred_mode = st.selectbox(
            "Preferred learning mode",
            ["Not specified", *COMPANY_INFO["training_modes"]],
        )
        qualification = st.text_input("Current qualification (optional)")
        message = st.text_area("Tell us what you are looking for")
        submitted = st.form_submit_button("Submit enquiry", type="primary")
    if submitted:
        if not name.strip():
            st.error("Please provide your full name.")
        elif not EMAIL_PATTERN.fullmatch(email.strip()):
            st.error("Please enter a valid email address, for example name@example.com.")
        elif not PHONE_PATTERN.fullmatch(phone.strip()):
            st.error("Please enter a valid 10-digit phone number.")
        else:
            details = [message.strip()] if message.strip() else []
            if course_category != "Not specified":
                details.append(f"Course category: {course_category}")
            if preferred_mode != "Not specified":
                details.append(f"Preferred learning mode: {preferred_mode}")
            if qualification.strip():
                details.append(f"Current qualification: {qualification.strip()}")
            if st.session_state.get("lead_source") == "Chatbot":
                recent_questions = [
                    re.sub(r"\s+", " ", item["content"]).strip()
                    for item in st.session_state.get("messages", [])
                    if item.get("role") == "user" and item.get("content", "").strip()
                ][-3:]
                if recent_questions:
                    summary = " | ".join(recent_questions)
                    summary = EMAIL_PATTERN.sub("[email]", summary)
                    summary = re.sub(r"\b\d[\d\s().+-]{7,}\d\b", "[phone]", summary)
                    details.append(f"Chat conversation summary: {summary[:600]}")
            lead_source = (
                "Chatbot"
                if st.session_state.get("lead_source") == "Chatbot"
                else "Website form"
            )
            lead_id = create_lead(
                name,
                email,
                phone,
                organization,
                interest,
                "\n".join(details),
                source=lead_source,
            )
            st.success(f"Thank you! Your enquiry has been recorded. Reference: #{lead_id}")

elif page == "Admin Dashboard":
    st.title("Admin Dashboard")
    password = st.text_input("Admin password", type="password", key="admin_password")
    if not settings.admin_password:
        st.warning("Set ADMIN_PASSWORD in your .env file before using the admin dashboard.")
    elif password != settings.admin_password:
        st.info("Enter the admin password above to view lead information.")
    else:
        selected_timezone = st.selectbox(
            "Display timestamps in",
            options=list(TIME_ZONES.keys()),
            index=0,
            help="Choose the timezone used for dashboard timestamps and current-day lead count.",
        )
        timezone_name = TIME_ZONES[selected_timezone]

        stats = get_dashboard_stats()
        import pandas as pd
        from datetime import datetime
        from zoneinfo import ZoneInfo

        # Count leads by the calendar day in the administrator's selected timezone.
        dashboard_leads = list_leads()
        if dashboard_leads:
            dashboard_df = pd.DataFrame(dashboard_leads)
            dashboard_utc_times = pd.to_datetime(
                dashboard_df["created_at"], utc=True, errors="coerce"
            )
            dashboard_local_times = dashboard_utc_times.dt.tz_convert(timezone_name)
            today_in_selected_zone = datetime.now(
                ZoneInfo(timezone_name)
            ).date()
            current_day_leads = int(
                (dashboard_local_times.dt.date == today_in_selected_zone).sum()
            )
        else:
            current_day_leads = 0

        metric_cards = [
            ("Total leads", stats["total"]),
            ("Today's leads", current_day_leads),
            ("New leads", stats["new"]),
            ("Contacted", stats["contacted"]),
            ("Converted", stats["converted"]),
            ("Qualified", stats["qualified"]),
            ("Closed", stats["closed"]),
        ]
        metric_cards_html = "".join(
            '<div class="admin-dashboard-metric">'
            f'<div class="admin-dashboard-metric-label">{label}</div>'
            f'<div class="admin-dashboard-metric-value">{value}</div>'
            "</div>"
            for label, value in metric_cards
        )
        st.markdown(
            f'<div class="admin-dashboard-metrics">{metric_cards_html}</div>',
            unsafe_allow_html=True,
        )
        st.subheader("Lead pipeline")
        leads = dashboard_leads
        if leads:
            # Keep the original UTC timestamp for filtering and convert only for display.
            all_leads_df = pd.DataFrame(leads)
            utc_times = pd.to_datetime(all_leads_df["created_at"], utc=True, errors="coerce")
            local_times = utc_times.dt.tz_convert(timezone_name)
            all_leads_df["created_at"] = local_times.dt.strftime("%Y-%m-%d %H:%M:%S %Z")

            st.markdown("#### Filter leads")
            filter_date_col, filter_interest_col, filter_status_col = st.columns(3)

            valid_dates = local_times.dropna().dt.date
            if not valid_dates.empty:
                min_date, max_date = valid_dates.min(), valid_dates.max()
                date_range = filter_date_col.date_input(
                    "Created date range",
                    value=(min_date, max_date),
                    min_value=min_date,
                    max_value=max_date,
                    help=f"Filter by lead creation date in {selected_timezone}.",
                    key="lead_date_filter",
                )
            else:
                date_range = ()

            available_interests = all_leads_df["interest"].dropna().unique().tolist()
            standard_interests = {"General Enquiry", "Other"}
            interest_options = ["All", "General Enquiry", "Other"] + sorted(
                value
                for value in available_interests
                if value and value not in standard_interests
            )
            available_statuses = {
                value for value in all_leads_df["status"].dropna().unique().tolist()
                if value
            }
            standard_statuses = {
                "new",
                "contacted",
                "qualified",
                "converted",
                "closed",
            }
            status_options = (
                ["All", "Today's Leads"]
                + sorted(standard_statuses)
                + sorted(available_statuses - standard_statuses)
            )
            selected_interest = filter_interest_col.selectbox(
                "Interest", interest_options, key="lead_interest_filter"
            )
            selected_status = filter_status_col.selectbox(
                "Lead status", status_options, key="lead_status_filter"
            )

            filtered_df = all_leads_df.copy()
            if len(date_range) == 2:
                start_date, end_date = date_range
                local_dates = local_times.dt.date
                filtered_df = filtered_df[
                    local_dates.between(start_date, end_date)
                ]
            if selected_interest != "All":
                filtered_df = filtered_df[
                    filtered_df["interest"] == selected_interest
                ]
            if selected_status == "Today's Leads":
                filtered_df = filtered_df[
                    local_times.dt.date == today_in_selected_zone
                ]
            elif selected_status != "All":
                filtered_df = filtered_df[
                    filtered_df["status"] == selected_status
                ]

            st.caption(f"Showing {len(filtered_df)} of {len(all_leads_df)} leads")
            filtered_df = filtered_df.rename(
                columns={"created_at": f"created_at ({selected_timezone})"}
            )
            # Pagination is applied after all filters so page counts reflect matching leads only.
            page_size_col, page_number_col = st.columns([1, 2])
            page_size = page_size_col.selectbox(
                "Rows per page",
                options=[10, 25, 50, 100],
                index=0,
                key="lead_page_size",
            )
            total_rows = len(filtered_df)
            total_pages = max(1, (total_rows + page_size - 1) // page_size)

            current_page = min(
                max(st.session_state.get("lead_current_page", 1), 1),
                total_pages,
            )
            if (
                "lead_current_page" in st.session_state
                and st.session_state["lead_current_page"] != current_page
            ):
                st.session_state["lead_current_page"] = current_page

            current_page = page_number_col.number_input(
                "Page",
                min_value=1,
                max_value=total_pages,
                value=current_page,
                step=1,
                key="lead_current_page",
            )

            start_index = (current_page - 1) * page_size
            end_index = min(start_index + page_size, total_rows)
            page_df = filtered_df.iloc[start_index:end_index]

            st.caption(
                f"Showing {start_index + 1 if total_rows else 0}-"
                f"{end_index} of {total_rows} matching leads "
                f"· Page {current_page} of {total_pages}"
            )
            st.dataframe(page_df, width="stretch", hide_index=True)
            st.subheader("Update lead status")
            lead_search = st.text_input(
                "Search lead",
                placeholder="Search by name, email, phone number, or lead ID...",
                key="lead_status_search",
            ).strip().casefold()

            matching_leads = [
                lead for lead in leads
                if not lead_search
                or any(
                    lead_search in str(lead.get(field, "") or "").casefold()
                    for field in ("id", "name", "email", "phone", "interest")
                )
            ]

            if matching_leads:
                st.caption(
                    f"Found {len(matching_leads)} matching lead(s). "
                    "Select a lead below to update its status."
                )
                lead_options = {
                    f'#{lead["id"]} — {lead["name"]} ({lead["email"]})': lead["id"]
                    for lead in matching_leads
                }
                selected = st.selectbox(
                    "Select lead",
                    list(lead_options.keys()),
                    key="lead_status_selected",
                )
                new_status = st.selectbox(
                    "New status",
                    ["new", "contacted", "qualified", "converted", "closed"],
                    key="lead_new_status",
                )
                if st.button("Update status", type="primary"):
                    update_lead_status(lead_options[selected], new_status)
                    st.success("Lead status updated.")
                    st.rerun()
            else:
                st.warning("No leads match your search. Try a different name, email, phone number, or ID.")
        else:
            st.info("No leads have been submitted yet.")
        st.subheader("Recent activity")
        activities = list_activities(30)
        if activities:
            activity_df = pd.DataFrame(activities)
            activity_df["created_at"] = activity_df["created_at"].apply(
                lambda value: display_local_time(value, timezone_name)
            )
            activity_df = activity_df.rename(
                columns={"created_at": f"created_at ({selected_timezone})"}
            )
            st.dataframe(activity_df, width="stretch", hide_index=True)
        else:
            st.caption("No activity recorded yet.")

        st.divider()
        st.subheader("Course management")
        selected_course = st.selectbox(
            "Course",
            get_course_names(),
            key="admin_course_selection",
        )
        course = COURSES[selected_course]
        st.markdown(
            f"**Level:** {course['level']}  \n"
            f"**Duration:** {course['duration']}  \n"
            f"**Fees:** {course['fees']}  \n"
            f"**Career paths:** {', '.join(course['career'])}"
        )
        with st.expander("View complete available syllabus"):
            for index, module in enumerate(course["syllabus"], start=1):
                st.markdown(f"{index}. {module}")
        st.caption(
            "The built-in catalog contains only details present in the provided "
            "Codenixia course data. Upload source documents to add or correct details."
        )

        st.subheader("Knowledge base management")
        embedding_profile = ""
        try:
            vector_status = get_vector_index_status()
            embedding_profile = vector_status.get("embedding_profile", "")
            status_col1, status_col2 = st.columns(2)
            status_col1.metric(
                "ChromaDB",
                "Persistent" if vector_status["persistent"] else "Not initialized",
            )
            status_col2.metric("Indexed chunks", vector_status["chunks"])
        except KnowledgeIndexingError as exc:
            st.error(str(exc))

        uploads = st.file_uploader(
            "Upload course documents",
            type=sorted({extension.lstrip(".") for extension in (
                ".pdf", ".docx", ".txt", ".md", ".csv", ".xlsx", ".pptx",
                ".html", ".htm", ".png", ".jpg", ".jpeg"
            )}),
            accept_multiple_files=True,
            key="course_document_upload",
            help="Supported formats include PDF, DOCX, TXT, Markdown, CSV, XLSX, PPTX, HTML, and OCR images.",
        )
        if st.button(
            "Index uploaded documents",
            type="primary",
            disabled=not uploads,
            key="index_course_documents",
        ):
            for uploaded in uploads or []:
                try:
                    result = ingest_uploaded_document(uploaded.name, uploaded.getvalue())
                    st.success(
                        f"{result['name']}: {result['status']} "
                        f"({result['chunk_count']} chunks)"
                    )
                except KnowledgeIndexingError as exc:
                    st.error(str(exc))

        if st.button("Index built-in course catalog", key="index_builtin_catalog"):
            try:
                result = reindex_knowledge_source(BUILTIN_SOURCE_ID)
                st.success(
                    f"{result['name']}: {result['status']} "
                    f"({result['chunk_count']} chunks)"
                )
            except KnowledgeIndexingError as exc:
                st.error(str(exc))

        knowledge_documents = list_knowledge_documents()
        if knowledge_documents:
            knowledge_table = pd.DataFrame(
                [
                    {
                        "Document": item["name"],
                        "Status": (
                            "re-index required"
                            if item["status"] == "indexed"
                            and item["embedding_profile"] != embedding_profile
                            else item["status"]
                        ),
                        "Embedding profile": item["embedding_profile"],
                        "Chunks": item["chunk_count"],
                        "Last updated (UTC)": item["updated_at"],
                        "Processing error": item["error"],
                    }
                    for item in knowledge_documents
                ]
            )
            st.dataframe(knowledge_table, hide_index=True)
            uploaded_documents = [
                item for item in knowledge_documents
                if item["source_id"] != BUILTIN_SOURCE_ID
            ]
            if uploaded_documents:
                document_choices = {
                    f"{item['name']} — {item['status']}": item["source_id"]
                    for item in uploaded_documents
                }
                selected_document = st.selectbox(
                    "Document actions",
                    list(document_choices),
                    key="knowledge_document_action",
                )
                action_col1, action_col2 = st.columns(2)
                if action_col1.button("Re-index selected document"):
                    try:
                        result = reindex_knowledge_source(document_choices[selected_document])
                        st.success(
                            f"{result['name']}: {result['status']} "
                            f"({result['chunk_count']} chunks)"
                        )
                    except (KnowledgeIndexingError, ValueError) as exc:
                        st.error(str(exc))
                if action_col2.button("Delete selected document"):
                    try:
                        delete_knowledge_source(document_choices[selected_document])
                        st.success("Document and its indexed chunks were removed.")
                        st.rerun()
                    except (KnowledgeIndexingError, ValueError) as exc:
                        st.error(str(exc))
        else:
            st.info("No course documents have been indexed yet.")

        st.subheader("Chatbot analytics")
        analytics = get_chat_analytics()
        analytics_columns = st.columns(5)
        analytics_columns[0].metric("Conversations", analytics["conversations"])
        analytics_columns[1].metric("Questions", analytics["questions"])
        analytics_columns[2].metric("Unanswered", analytics["unanswered"])
        analytics_columns[3].metric("Interested users", analytics["interested"])
        analytics_columns[4].metric("Chatbot leads", analytics["chatbot_leads"])
        if analytics["top_courses"]:
            course_df = pd.DataFrame(analytics["top_courses"]).rename(
                columns={"course": "Course", "count": "Questions"}
            )
            st.markdown("#### Most searched courses")
            st.bar_chart(course_df, x="Course", y="Questions")
        if analytics["top_questions"]:
            question_df = pd.DataFrame(analytics["top_questions"]).rename(
                columns={"question": "Question", "count": "Asked"}
            )
            st.markdown("#### Frequently asked questions")
            st.dataframe(question_df, hide_index=True)

else:
    st.title("About Codenixia")
    st.markdown("""
    **Codenixia AI Technology Institute** offers professional technology training,
    practical projects, and career-focused support.

    This platform brings together public course information, a multilingual AI course
    assistant, enquiry management, and optional email notifications.
    """)
    st.caption("AI-powered lead generation platform")
