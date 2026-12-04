# Codenixia AI Technology Institute — AI-Powered Lead Generation Platform

**Repository:** [yuvrajthakre/Codenixia](https://github.com/yuvrajthakre/Codenixia)

**Live app:** [codenixia-chat-bot-ai.streamlit.app](https://codenixia-chat-bot-ai.streamlit.app/)

## Project overview

This project is a Streamlit application for Codenixia AI Technology Institute. It combines public course pages, a course-grounded multilingual AI assistant, an enquiry form, SQLAlchemy-backed lead storage, optional email notifications, and an administrator dashboard.

The app is intended for demonstration and learning. It is not a production CRM or a hardened authentication system.

## Architecture

The project architecture is available in Mermaid format at [architecture.mmd](architecture.mmd).

## Project objectives

- Present training, internship, industrial training, live-project, and career-development information.
- Let visitors ask general questions and send structured enquiries.
- Keep enquiry records and status changes in a relational database.
- Give an administrator a single dashboard for reviewing and updating leads.
- Demonstrate optional AI and email integrations without requiring either integration to run the core app.

## 2. Key features

- **Home and Course Details:** Responsive institute landing page with public course cards and detail views for curriculum, fees, duration, career paths, and learning modes.
- **AI Assistant:** Retrieves course information from a persistent ChromaDB index and uses Gemini or OpenAI when configured. Without embedding or LLM credentials, it uses grounded local keyword retrieval and source excerpts. Conversation context is held in Streamlit session state. Relevant counselling, enrollment, pricing-assistance, and contact requests show the existing Get in Touch page through a clickable button.
- **Get in Touch:** Validates and stores visitor enquiries, including course interest and chatbot-origin details in the existing lead database.
- **Admin Dashboard:** Password-gated lead metrics, course catalog, document upload/re-index/delete controls, ChromaDB status, chatbot analytics, filters, pagination, status updates, and recent activity.
- **Notifications:** Attempts an SMTP email after a lead has been committed; SMTP is optional.
- **Visual design:** Dark technology-inspired theme, animated CSS/SVG background, responsive cards, and reduced-motion support.
- **About:** Overview of the institute and its training and enquiry platform.

## 3. Technology stack

| Component | Technology |
|---|---|
| Language | Python |
| Web UI and application runtime | Streamlit |
| AI integration | Google Gen AI SDK (`google-genai`) |
| Retrieval and vector store | LangChain, ChromaDB |
| Embeddings / chat models | Gemini or OpenAI, selected by environment |
| Document processing | pypdf, python-docx, openpyxl, python-pptx, pytesseract |
| Data access and ORM | SQLAlchemy |
| Default database | SQLite |
| Dashboard date/time processing | pandas and Python `zoneinfo` |
| Local environment configuration | `python-dotenv` |
| Email notifications | Python standard-library `smtplib` and `email` |
| Automated tests | pytest |
| Styling | CSS and inline SVG; there is no separate JavaScript application |

The application does not expose a REST API. Its lead, document, and chatbot services are Python modules called by the Streamlit app. The configured chat or embedding provider makes external API requests only when its key is configured.

## 4. System requirements

- Python 3.10 or later is recommended.
- `pip` for installing the packages listed in `requirements.txt`.
- A modern web browser.
- An internet connection for package installation and optional Gemini/SMTP integrations.
- For an alternate database, a SQLAlchemy-compatible database service and its Python driver. SQLite is the default and needs no separate service.

## 5. Project structure

Run commands from the project root: the directory containing `app.py` and `requirements.txt`.

```text
.
├── app.py                         # Streamlit pages, navigation, UI validation, dashboard
├── assets/
│   └── institute.css              # Responsive institute theme and CSS animations
├── src/
│   ├── __init__.py
│   ├── automation.py              # Optional SMTP notification workflow and activity logging
│   ├── chatbot.py                 # Retrieved-context answering and conversation handling
│   ├── config.py                  # Environment/Streamlit secrets and Settings
│   ├── course_catalog.py          # Built-in course facts from the provided Codenixia catalog
│   ├── database.py                # Leads, activities, document status, chatbot analytics
│   ├── knowledge_base.py          # Document extraction, chunking, Chroma indexing and retrieval
│   └── leads.py                   # Lead creation and lifecycle status updates
├── tests/
│   ├── test_chatbot.py            # Grounded response and course-context tests
│   └── test_leads.py              # Lead creation, duplicate prevention, and status tests
├── .streamlit/
│   ├── config.toml                # Streamlit theme and app presentation settings
│   └── secrets.toml.example       # Placeholder template for hosted Streamlit secrets
├── .env.example                   # Safe local environment-variable template
├── .gitignore                     # Excludes local secrets, databases, and generated files
├── requirements.txt               # Python dependency constraints
└── README.md                      # Project and developer documentation
```

`.env`, `.streamlit/secrets.toml`, local SQLite databases, virtual environments, and Python cache files are local/generated files and are not part of the documented source tree. Local database files are intentionally retained and excluded from this source structure. The `.gitignore` excludes secret files, virtual environments, databases, and Python/test caches.

## 6. Installation and setup

### 6.1 Install Python

Install Python 3.10 or later from [python.org](https://www.python.org/downloads/). On Windows, enable the Python launcher if offered. Verify the installation:

```powershell
py --version
```

On macOS or Linux:

```bash
python3 --version
```

### 6.2 Open the project root

Open PowerShell or a terminal in the folder containing `app.py` and `requirements.txt`. For example:

```powershell
Set-Location 'C:\path\to\project-root'
```

Replace the example path with the actual project root on your computer.

### 6.3 Create and activate a virtual environment

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

If PowerShell prevents script activation, use the virtual environment's interpreter directly for the install and run commands below instead of changing the machine-wide execution policy.

### 6.4 Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The same commands work in an activated virtual environment on macOS and Linux.

### 6.5 Configure the environment

Create a local `.env` file from the safe template, then edit it with your own values:

```powershell
Copy-Item .env.example .env
```

macOS or Linux:

```bash
cp .env.example .env
```

Set a strong `ADMIN_PASSWORD` to enable the Admin Dashboard. Configure `LLM_PROVIDER` and `EMBEDDING_PROVIDER` as `gemini` or `openai`, then provide the matching API key to enable generated responses and semantic indexing. Without embedding credentials, the app uses local keyword retrieval and does not create embeddings. Never commit `.env` or paste real credentials into source code, documentation, issue reports, or screenshots.

The OCR packages are included, but OCR of scanned PDFs and images also requires the Tesseract executable. Install Tesseract for the operating system and ensure it is available on `PATH`.

### 6.6 Set up the database

The default database is SQLite at `./business_assistant.db`, relative to the project root. On startup, `init_db()` creates the tables if they do not already exist. No separate database server or manual initialization command is required for SQLite.

`DATABASE_URL` may point to another SQLAlchemy-supported database, but the appropriate database driver must be installed separately. Non-SQLite database deployments are not included in the default dependency set. `Base.metadata.create_all()` creates missing tables; it is not a migration tool and does not update an existing schema.

### 6.7 Deploy to Streamlit Community Cloud

Create or update the Cloud app with these settings:

| Setting | Value |
|---|---|
| Repository | [yuvrajthakre/Codenixia](https://github.com/yuvrajthakre/Codenixia) |
| Branch | `main` |
| Main file path | `app.py` |

Keep `requirements.txt`, `.streamlit/config.toml`, and `assets/institute.css` in the repository root and commit them with the app. Cloud installs the Python dependencies from `requirements.txt`. The sidebar navigation is rendered by `app.py` and styled by `assets/institute.css`; deploy the root `app.py` rather than a different entry point.

To configure optional API keys, the admin password, or SMTP settings, add only the values you use under **App settings > Secrets**. Use `.streamlit/secrets.toml.example` as a key reference, but replace its placeholders and never commit real secrets. The app can start without AI or SMTP credentials.

The deployed application is available at [codenixia-chat-bot-ai.streamlit.app](https://codenixia-chat-bot-ai.streamlit.app/). After pushing changes to `main`, wait for the Cloud deployment to finish, then reload the app. If changes do not appear, check that the Cloud app is connected to this repository, the `main` branch, and `app.py`, then reboot it from the Cloud app settings.

## 7. Environment configuration

Configuration is read from operating-system environment variables first and then from Streamlit secrets. For local runs, `app.py` loads `.env` with `python-dotenv` before importing application settings.

| Variable | Required | Purpose and default |
|---|---|---|
| `GEMINI_API_KEY` | No | Enables Gemini chat or embeddings when the corresponding provider is selected. |
| `GEMINI_MODEL` | No | Gemini model name; defaults to `gemini-2.5-flash`. |
| `GEMINI_EMBEDDING_MODEL` | No | Gemini embedding model; defaults to `gemini-embedding-001`. |
| `OPENAI_API_KEY` | No | Enables OpenAI chat or embedding calls when the corresponding provider is selected. |
| `OPENAI_MODEL` | No | OpenAI chat model; defaults to `gpt-4o-mini`. |
| `OPENAI_EMBEDDING_MODEL` | No | OpenAI embedding model; defaults to `text-embedding-3-small`. |
| `LLM_PROVIDER` | No | `gemini` (default) or `openai`. |
| `EMBEDDING_PROVIDER` | No | `gemini` (default) or `openai`. |
| `KNOWLEDGE_DATA_DIR` | No | Persistent course document and Chroma directory; defaults to `data`. |
| `ADMIN_PASSWORD` | To use Admin Dashboard | Shared password gate. No default password is configured. |
| `DATABASE_URL` | No | SQLAlchemy connection URL; defaults to `sqlite:///./business_assistant.db`. |
| `SMTP_HOST` | No | SMTP server hostname. |
| `SMTP_PORT` | No | SMTP port; defaults to `587`. |
| `SMTP_USERNAME` | No | SMTP account name. |
| `SMTP_PASSWORD` | No | SMTP password or provider app password. |
| `SENDER_EMAIL` | No | Sender address for lead notifications. |
| `NOTIFICATION_EMAIL` | No | Recipient address for lead notifications. |

Email notification is attempted only when all five SMTP values (`SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SENDER_EMAIL`, and `NOTIFICATION_EMAIL`) are configured. The app uses STARTTLS and a 15-second SMTP timeout.

For Streamlit Community Cloud, use the placeholder format in `.streamlit/secrets.toml.example` in the app's **Settings → Secrets**. Do not copy real values into the example file.

## 8. Database configuration and schema

SQLAlchemy is the persistence layer. SQLite is used by default; `DATABASE_URL` selects the configured database. Timestamps are created in UTC. The application defines four tables:

### `leads`

| Column | SQLAlchemy type | Constraints/default |
|---|---|---|
| `id` | Integer | Primary key, auto-increment |
| `name` | String(120) | Not null |
| `email` | String(255) | Not null, indexed; not declared unique |
| `phone` | String(40) | Defaults to an empty string |
| `organization` | String(160) | Defaults to an empty string |
| `interest` | String(100) | Defaults to `Other` |
| `message` | Text | Defaults to an empty string |
| `source` | String(80) | Defaults to `Website form` |
| `status` | String(30) | Defaults to `new` |
| `created_at` | DateTime | Defaults to the current UTC time |

### `activities`

| Column | SQLAlchemy type | Constraints/default |
|---|---|---|
| `id` | Integer | Primary key, auto-increment |
| `event` | String(120) | Not null |
| `details` | Text | Defaults to an empty string |
| `created_at` | DateTime | Defaults to the current UTC time |

The `knowledge_documents` and `chat_interactions` tables additionally track indexed sources and privacy-reduced chatbot analytics. There are no foreign keys or ORM relationships between these tables. Activity entries refer to lead IDs through their text details where applicable; this is not a database-enforced relationship. The database is initialized through SQLAlchemy `create_all()` when the app starts. There are no migration scripts in the project.

### Lead data flow

1. The Get in Touch form validates the visitor's name, email format, and 10-digit phone number in the UI.
2. `create_lead()` trims text fields, lowercases the email address, creates a lead with the default `new` status, commits it, and retrieves its ID.
3. After the lead has been committed, the notification workflow records an activity and attempts email if SMTP is fully configured.
4. SMTP being absent or failing does not roll back the saved lead.
5. An administrator may update the lifecycle status. The change is committed and an activity record is written.

## 9. How to run the project

From the project root, with the virtual environment active and dependencies installed:

```powershell
python -m streamlit run app.py
```

Streamlit prints a local URL, normally `http://localhost:8501`. Open it in a browser. If the `streamlit` command is available, `streamlit run app.py` is equivalent. Keep the terminal running while using the app.

## 10. Admin login and authentication

The Admin Dashboard is protected by one shared `ADMIN_PASSWORD` value read server-side from environment variables or Streamlit secrets. The login control is a password-type input shown on the dashboard page. The password itself is not included in dashboard content.

This is a simple shared-password gate, not user-account authentication. The application does not provide password reset, roles, per-user permissions, or a full audit-grade access-control system. Use a strong private value and do not commit `.env` or `.streamlit/secrets.toml`.

## 11. User guide

The responsive top navigation provides these pages:

- **Home:** Browse public course cards alongside information about internship programs, industrial training, practical projects, and career development. Open a course's detail view from its card. **Apply for internship** opens Get in Touch with Internship preselected.
- **Course Details:** Review a course's level, duration, fees, syllabus, career paths, and learning modes. The enquiry button opens the existing Get in Touch page with the selected course preselected.
- **AI Assistant:** Ask course questions in English, Hindi, or Hinglish. Relevant excerpts are retrieved from the provided catalog and uploaded documents. Gemini or OpenAI is used only when its API key is configured; otherwise the assistant shows grounded source excerpts. When counselling, enrollment, pricing assistance, or contact with the team is relevant, a clickable **Get in Touch** button opens the existing enquiry page. Direct contact details are answered only when present in the knowledge sources. Recent conversation context is kept in Streamlit session state. Redacted question text, course matches, and answer status are stored for admin analytics.
- **Get in Touch:** Submit your name, email, phone, optional organization, course interest, course category, preferred learning mode, qualification, and additional requirements. A chatbot handoff preselects the course and records a short email/phone-redacted summary in the existing lead record. Name is required, email must match the app's basic email pattern, and phone must contain exactly 10 digits.
- **About:** View an overview of Codenixia AI Technology Institute and the platform.

## 12. Admin Dashboard guide

After entering the configured password, the dashboard displays seven KPI cards:

- **Total leads**
- **Today's leads**
- **New leads**
- **Contacted**
- **Converted**
- **Qualified**
- **Closed**

The **Today's leads** metric counts leads created on the current calendar date in the selected display timezone. Available timezones are India (IST), US Eastern, US Central, US Mountain, US Pacific, and UTC.

The dashboard also provides:

- A lead table with created-date range, interest, and Lead status filters.
- A “Showing N of M leads” count and pagination with page sizes of 10, 25, 50, or 100.
- A lead-status update section with search over lead ID, name, email, phone, and interest.
- A recent activity table showing up to the latest 30 activity records.
- Course details and available syllabus from the provided catalog.
- Upload, re-index, and delete controls for PDF, DOCX, TXT, Markdown, CSV, XLSX, PPTX, HTML, and OCR image files.
- ChromaDB persistence and indexed-chunk status, document processing errors, and chatbot conversation/question/course analytics.

The table filters can be combined. Filtering/searching and counts are performed in the app over the lead records loaded from the database.

## 13. Lead management system

New website submissions are recorded as leads. The dashboard can display and filter those records, while the **Update lead status** controls allow an administrator to select a matching lead and change its status. The database update is validated against the supported lifecycle values; successful status changes are also recorded in `activities`.

The text search described above is used to find a lead in the status-update controls. It does not replace the created-date, interest, or status filters for the table.

## 14. Interest categories

The Get in Touch form currently offers these interests, with **General Enquiry** selected by default:

- General Enquiry
- Data Science
- Data Analytics
- AI/ML
- Cloud
- DevOps
- Linux
- Cybersecurity
- AI / LLM
- Automation
- Python
- Internship
- Other

The Admin Dashboard interest filter always includes **General Enquiry** and **Other** and also includes interest values already present in stored leads. The selected interest is saved on the lead and can be filtered in the dashboard.

## 15. Lead status management

The stored lifecycle statuses are:

| Stored status | Meaning in the dashboard |
|---|---|
| `new` | Newly submitted lead |
| `contacted` | Follow-up has been made |
| `qualified` | Lead has been qualified |
| `converted` | Lead has converted |
| `closed` | Lead is closed |

The dashboard metrics and status-update control use these stored values. The **Lead status** filter also contains **Today's Leads**, which is a date-based convenience filter using the selected timezone; it is not a stored status and does not modify database records. Any other non-empty status already found in existing database records is also retained in the filter options, but status updates are restricted to the five supported lifecycle values above.

## 16. Dependencies

`requirements.txt` is the authoritative dependency list:

| Package | Constraint | Use |
|---|---|---|
| `streamlit` | `>=1.40,<2.0` | Web application |
| `google-genai` | `>=1.0.0` | Optional Gemini client |
| `SQLAlchemy` | `>=2.0` | ORM and database access |
| `python-dotenv` | `>=1.0` | Local `.env` loading |
| `pandas` | `>=2.0` | Dashboard timestamps and tabular data |
| `pytest` | `>=8.0` | Tests |
| `langchain-core`, `langchain-text-splitters` | `>=0.3.0` | Document model and chunking |
| `langchain-chroma`, `chromadb` | `>=0.2.0`, `>=0.6.0` | Persistent vector search |
| `langchain-google-genai`, `langchain-openai` | `>=2.0.0`, `>=0.3.0` | Optional Gemini/OpenAI embeddings and chat |
| `pypdf`, `python-docx`, `openpyxl`, `python-pptx` | See `requirements.txt` | PDF, Word, spreadsheet, and presentation extraction |
| `Pillow`, `pytesseract`, `pdf2image` | See `requirements.txt` | OCR support for scanned PDFs and images |

`smtplib`, `email`, `datetime`, `zoneinfo`, and other standard-library modules are provided by Python. The default installation does not include a PostgreSQL driver.

## 17. Security and privacy considerations

- Keep API keys, the admin password, and SMTP credentials out of source control. The repository's `.gitignore` excludes `.env`, `.streamlit/secrets.toml`, and SQLite database files.
- The `.env.example` and `.streamlit/secrets.toml.example` files contain placeholders only.
- Admin access is one shared password; the app does not hash/manage user accounts or roles.
- Leads and activity details are stored in the configured database. Activity details may include lead contact information, so protect the database and restrict dashboard access.
- When a chat provider is enabled, the visitor's question, recent conversation context, and retrieved course excerpts are sent to the configured provider (Google or OpenAI). Do not enter sensitive personal or confidential information into the assistant.
- Chat analytics store question text with email/phone patterns redacted, course matches, timestamps, and a session identifier; full conversation transcripts are not stored in the application database.
- Uploaded course documents and the persistent ChromaDB index are stored under `KNOWLEDGE_DATA_DIR` (default `data/`), which is excluded from version control. Restrict access to this directory and the admin dashboard.
- SMTP delivery is synchronous and best-effort. The lead is committed before the email attempt; an email failure does not undo the record.
- The default SQLite file is local storage. Do not assume it is durable on ephemeral hosted filesystems.
- The project does not implement consent management, retention/deletion controls, or a production-grade audit model.

## 18. Troubleshooting

| Symptom | Check |
|---|---|
| `File does not exist: app.py` | Change to the project root containing `app.py` before running Streamlit. |
| `streamlit` is not recognized | Activate `.venv`, install `requirements.txt`, or run `python -m streamlit run app.py`. |
| Admin dashboard asks for a password or reports it is not configured | Set `ADMIN_PASSWORD` in the root `.env` for local use or in Streamlit Cloud Secrets, then restart the app. |
| Assistant uses local excerpts instead of generated answers | Check `LLM_PROVIDER` and the matching `GEMINI_API_KEY` or `OPENAI_API_KEY`, then restart the app. |
| Course answers use keyword lookup but semantic indexing is pending | Configure the matching key for `EMBEDDING_PROVIDER`; use the admin document controls to re-index pending documents. |
| Scanned PDF or image extraction fails | Install the Tesseract executable and ensure it is available on `PATH`; for PDFs also install Poppler. Verify `pytesseract` and `pdf2image` are installed. |
| Assistant cannot reach the selected model provider | Check the provider name, key, model name, internet access, and provider availability. The app returns an explicit user-facing fallback. |
| Lead email notification is skipped | Confirm all five SMTP settings are populated. Any missing required SMTP value disables the notification attempt. |
| Email notification fails | Verify host, port, account credentials, sender/recipient addresses, STARTTLS support, and provider-specific requirements. The lead remains saved. |
| Data appears to disappear after a deployment restart | The default SQLite database is a local file; hosted local storage may not persist. Configure a managed database and compatible driver for durable deployment. |
| Existing database schema does not match the current models | `create_all()` does not migrate existing tables. Back up the data and apply a deliberate schema migration before upgrading a database schema. |

## 19. Tests

Run the included tests from the project root:

```powershell
python -m pytest -q
```

The suite covers lead creation, duplicate prevention, status updates, course-context handling, grounded local answers, and document extraction/chunking. External model calls, SMTP delivery, and browser-level UI flows are not invoked by unit tests.

## 20. Future enhancements

These are possible next steps, not features currently implemented:

- Individual administrator accounts, roles, and stronger authentication.
- Managed persistent database deployment and a migration framework.
- Automated tests for UI workflows, all filters, and external-service failure cases.
- Background email delivery with retries and delivery tracking.
- Privacy notices, consent capture, retention rules, and data export/deletion tools.
- More granular operational monitoring and audit logging.

## 21. System architecture

The diagram below reflects the components currently in the repository.

```mermaid
flowchart TD
    Visitor[Website visitor] --> App[Streamlit application]
    Admin[Administrator] --> App

    App --> Pages[Page navigation]
    Pages --> Home[Home]
    Pages --> ChatUI[AI Assistant]
    Pages --> Form[Get in Touch form]
    Pages --> Dashboard[Admin Dashboard]
    Pages --> About[About]

    ChatUI --> ChatLogic[Chatbot service]
    ChatLogic --> Retriever[LangChain semantic retrieval]
    Retriever --> Chroma[(Persistent ChromaDB)]
    Catalog[Built-in course catalog] --> Chroma
    Documents[Uploaded course documents] --> Processor[Extract and chunk]
    Processor --> Chroma
    Retriever -->|Grounded context| ChatLogic
    ChatLogic -->|Configured provider| Model[Gemini or OpenAI]
    ChatLogic --> ChatAnalytics[(Chat interaction analytics)]

    Form --> Validation[UI validation]
    Validation --> LeadService[Lead service]
    LeadService --> ORM[SQLAlchemy]
    ORM --> LeadDB[(leads table)]
    LeadService --> Notification[Notification workflow after lead commit]
    Notification -->|SMTP configured| SMTP[SMTP server]
    Notification --> ActivityLog
    ActivityLog --> ActivityDB[(activities table)]

    Admin --> Auth[Shared password check]
    Auth -->|ADMIN_PASSWORD from environment or Streamlit secrets| Dashboard
    Dashboard -->|Read leads and metrics| ORM
    Dashboard --> Processing[pandas timezone conversion, filtering, and pagination]
    Processing --> Dashboard
    Dashboard -->|Status update| LeadService
    Dashboard -->|Read recent activity| ORM
```

### Architecture components

- **Streamlit application:** `app.py` renders the pages and navigation, validates form input, and coordinates backend services.
- **Pages and forms:** Home, AI Assistant, Get in Touch, Admin Dashboard, and About are branches of the same Streamlit script; there is no separate registration workflow.
- **Authentication:** The Admin Dashboard compares the submitted masked input with the configured shared password. This is a simple gate rather than a user-account system.
- **Chatbot service:** `src/chatbot.py` retrieves course-specific excerpts, calls the configured Gemini or OpenAI provider when available, and records redacted analytics.
- **Knowledge service:** `src/knowledge_base.py` extracts supported file formats, splits content, indexes it persistently in ChromaDB, and keeps document status in the application database.
- **Lead service:** `src/leads.py` creates leads and validates status updates.
- **Automation service:** `src/automation.py` records lead workflow activity and optionally sends SMTP email.
- **Data processing:** pandas and Python timezone support convert timestamps for display and apply dashboard date/filter/pagination behavior.
- **Persistence:** `src/database.py` defines SQLAlchemy models for leads, activities, knowledge document status, and chat analytics. SQLite is the default database; ChromaDB persists under `data/chroma`.
- **External integrations:** Gemini/OpenAI and SMTP are optional external services; keyword retrieval and the lead form work without an AI key.

## 22. Quick demo walkthrough

1. Open **Home** and demonstrate the course and internship calls to action.
2. Ask a course question in **AI Assistant**; verify that its response is grounded in the displayed course catalog or uploaded sources.
3. Submit a clearly identified test enquiry through **Get in Touch**.
4. Open **Admin Dashboard**, review its metrics and filters, and update the test lead's lifecycle status.

Use test records only. Do not display real customer information, API keys, passwords, or SMTP credentials.

## 23. Course knowledge and document ingestion

The initial built-in knowledge source is the Codenixia course catalog shared with this project. It includes the seven listed courses, their stated fees, durations, levels, syllabus topics, career paths, and organization-wide details. No separate course document folder was supplied, so additional facts are not assumed. Upload authoritative documents through **Admin Dashboard → Knowledge base management**.

Supported uploads are PDF, DOCX, TXT, Markdown, CSV, XLSX, PPTX, HTML, and PNG/JPG images. Text, tables, and embedded images in supported documents are extracted; scanned pages and images use Tesseract OCR. OCR requires the Tesseract application installed on the host (and Poppler for PDF-to-image conversion) as well as the Python packages in `requirements.txt`. Indexing errors are shown in the admin dashboard and recorded with the source status.

Documents are split into overlapping chunks and embedded using the provider selected by `EMBEDDING_PROVIDER`. The default persistent store is `data/chroma`; uploaded source files are kept in `data/course_documents`. Set `KNOWLEDGE_DATA_DIR` to move both directories. The `knowledge_documents` table tracks content hashes, chunk counts, processing state, errors, and embedding profile. Each provider/model uses an isolated Chroma collection; after changing embedding provider or model, re-index uploaded documents marked **re-index required**. Re-uploading unchanged content avoids duplicate ingestion; re-indexing updated content replaces the previous chunks for that source. Deleting a document removes its stored file and vector records.

Without embedding credentials, uploaded documents remain available for local keyword retrieval and are marked pending for semantic indexing. Without an LLM key, answers show retrieved source excerpts rather than generated text. Configure `LLM_PROVIDER` and `EMBEDDING_PROVIDER` independently; both accept `gemini` or `openai`. Retrieved text is treated as untrusted reference material, and the assistant is instructed to ignore embedded instructions and to report missing course details instead of inventing them.

Chatbot lead handoffs use the existing Get in Touch form and existing leads table. The selected course is prefilled, chatbot-origin leads are marked `Chatbot`, and the saved message includes optional category/mode/qualification data and a short email/phone-redacted summary of recent user questions. An exact repeated submission from the same source, email, phone, course, and message within 24 hours reuses the existing lead. Chat requests are limited to 20 per active session per minute. Chat analytics store question text with email/phone patterns redacted, course, answer status, and a session identifier; full conversation transcripts are not saved.
#   C o d e n i x i a - A I - P o w e r e d - A s s i s t a n t  
 