"""Course information taken from the Codenixia catalog provided with the project."""

from __future__ import annotations

import re
from typing import Any

COMPANY_INFO: dict[str, Any] = {
    "name": "Codenixia",
    "location": "Pune, India",
    "website": "https://www.codenixia.com",
    "email": "admissions@codenixia.com",
    "training_modes": ["Live Online", "Classroom (Pune)", "Hybrid"],
    "highlights": [
        "Hands-on real-world capstone projects",
        "1-on-1 mentorship and doubt resolution",
        "Resume building, mock interviews, and placement assistance",
        "Internship and industry certification support",
    ],
}

COURSES: dict[str, dict[str, Any]] = {
    "Data Science": {
        "aliases": ["data science", "ds", "data scientist"],
        "duration": "6 Months",
        "fees": "INR 45,000 (EMI options available)",
        "level": "Beginner to Advanced",
        "syllabus": [
            "Python Programming, NumPy & Pandas",
            "Statistics, Probability & Exploratory Data Analysis (EDA)",
            "Data Visualization (Matplotlib, Seaborn, Plotly)",
            "Supervised & Unsupervised Machine Learning",
            "SQL & Database Management",
            "Deep Learning Basics & End-to-End Capstone Project",
        ],
        "career": [
            "Data Scientist",
            "ML Data Analyst",
            "Applied AI Associate",
            "Business Intelligence Specialist",
        ],
    },
    "Data Analytics": {
        "aliases": ["data analytics", "data analyst", "analytics", "power bi", "tableau"],
        "duration": "4 Months",
        "fees": "INR 30,000 (EMI options available)",
        "level": "Beginner Friendly",
        "syllabus": [
            "Advanced Excel & Business Reporting",
            "SQL Queries, Joins & Window Functions",
            "Python for Data Analysis (Pandas & NumPy)",
            "Power BI & Tableau Interactive Dashboards",
            "KPI Design, A/B Testing & Business Storytelling",
        ],
        "career": ["Data Analyst", "Business Analyst", "BI Developer", "Operations Analyst"],
    },
    "AI/ML": {
        "aliases": [
            "ai/ml",
            "ai ml",
            "aiml",
            "artificial intelligence",
            "machine learning",
            "generative ai",
            "gen ai",
            "llm",
        ],
        "duration": "6 Months",
        "fees": "INR 50,000 (EMI options available)",
        "level": "Intermediate to Advanced",
        "syllabus": [
            "Python, Linear Algebra & Optimization Foundations",
            "Machine Learning Algorithms (Regression, Trees, Ensembles)",
            "Deep Learning with PyTorch / TensorFlow (CNNs, RNNs)",
            "NLP, Transformers & Large Language Models (LLMs)",
            "RAG Pipelines, Prompt Engineering & AI Agents",
            "Model Deployment with FastAPI & Streamlit",
        ],
        "career": [
            "AI/ML Engineer",
            "Generative AI Developer",
            "LLM Application Engineer",
            "NLP Engineer",
        ],
    },
    "Cloud": {
        "aliases": ["cloud", "cloud computing", "aws", "azure", "gcp"],
        "duration": "3.5 Months",
        "fees": "INR 32,000 (EMI options available)",
        "level": "Beginner to Intermediate",
        "syllabus": [
            "Cloud Architecture & Virtualization Fundamentals",
            "AWS Core Services (EC2, S3, IAM, VPC, RDS, Lambda)",
            "Microsoft Azure & GCP Overview",
            "Cloud Networking, Load Balancing & Auto Scaling",
            "Cloud Security, Cost Optimization & Monitoring",
        ],
        "career": [
            "Cloud Engineer",
            "AWS Solutions Architect Associate",
            "Cloud Support Engineer",
            "Infrastructure Associate",
        ],
    },
    "DevOps": {
        "aliases": ["devops", "dev ops", "ci/cd", "cicd", "docker", "kubernetes"],
        "duration": "4 Months",
        "fees": "INR 38,000 (EMI options available)",
        "level": "Intermediate",
        "syllabus": [
            "Git, GitHub Workflows & Branching Strategies",
            "CI/CD Pipelines with GitHub Actions & Jenkins",
            "Containerization with Docker & Docker Compose",
            "Container Orchestration with Kubernetes",
            "Infrastructure as Code (Terraform & Ansible)",
            "Monitoring & Logging (Prometheus & Grafana)",
        ],
        "career": [
            "DevOps Engineer",
            "Site Reliability Engineer (SRE)",
            "Build & Release Engineer",
            "Platform Engineer",
        ],
    },
    "Linux": {
        "aliases": ["linux", "ubuntu", "red hat", "rhel", "shell scripting", "bash"],
        "duration": "2 Months",
        "fees": "INR 15,000",
        "level": "Beginner to Intermediate",
        "syllabus": [
            "Linux Architecture, Filesystem & CLI Mastery",
            "User, Group & Permission Management",
            "Process Management, Systemd & Networking Tools",
            "Package Management & Storage Administration",
            "Bash / Shell Scripting & Cron Automation",
        ],
        "career": [
            "Linux System Administrator",
            "Systems Engineer",
            "Technical Support Engineer",
            "Junior DevOps / Cloud Admin",
        ],
    },
    "Cybersecurity": {
        "aliases": ["cybersecurity", "cyber security", "ethical hacking", "soc", "infosec"],
        "duration": "5 Months",
        "fees": "INR 42,000 (EMI options available)",
        "level": "Beginner to Advanced",
        "syllabus": [
            "Networking Fundamentals, TCP/IP & Firewalls",
            "Information Security Principles & Threat Modeling",
            "Vulnerability Assessment & Penetration Testing (VAPT)",
            "Web Application Security (OWASP Top 10)",
            "SIEM, SOC Operations & Incident Response",
        ],
        "career": [
            "Cybersecurity Analyst",
            "SOC Analyst",
            "Penetration Tester",
            "Information Security Associate",
        ],
    },
}

_HINDI_COURSE_ALIASES = {
    "डेटा साइंस": "Data Science",
    "डेटा एनालिटिक्स": "Data Analytics",
    "एआई/एमएल": "AI/ML",
    "क्लाउड": "Cloud",
    "डेवऑप्स": "DevOps",
    "लिनक्स": "Linux",
    "साइबर सिक्योरिटी": "Cybersecurity",
}


def get_course_names() -> list[str]:
    return list(COURSES)


def find_course_names(query: str) -> list[str]:
    normalized = query.casefold()
    for alias, course_name in _HINDI_COURSE_ALIASES.items():
        if alias in normalized:
            normalized += f" {course_name.casefold()}"
    matches = []
    for name, course in COURSES.items():
        terms = [name, *course["aliases"]]
        if any(
            re.search(
                rf"(?<![a-z0-9]){re.escape(term.casefold())}(?![a-z0-9])",
                normalized,
            )
            for term in terms
        ):
            matches.append(name)
    return matches


def find_course_name(query: str) -> str | None:
    matches = find_course_names(query)
    return matches[0] if matches else None


def course_documents() -> list[dict[str, Any]]:
    documents = [
        {
            "text": (
                f"Organization: {COMPANY_INFO['name']} ({COMPANY_INFO['location']}). "
                f"Website: {COMPANY_INFO['website']}. Admissions email: {COMPANY_INFO['email']}. "
                f"Training modes: {', '.join(COMPANY_INFO['training_modes'])}. "
                f"Program highlights: {'; '.join(COMPANY_INFO['highlights'])}."
            ),
            "metadata": {
                "course": "General",
                "category": "Organization",
                "module": "General information",
                "source_name": "Provided Codenixia course catalog",
            },
        }
    ]
    for name, course in COURSES.items():
        overview = (
            f"Course: {name}. Level: {course['level']}. Duration: {course['duration']}. "
            f"Fees: {course['fees']}. Career paths: {', '.join(course['career'])}."
        )
        documents.append(
            {
                "text": overview,
                "metadata": {
                    "course": name,
                    "category": "Course overview",
                    "module": "Overview",
                    "source_name": "Provided Codenixia course catalog",
                },
            }
        )
        for index, topic in enumerate(course["syllabus"], start=1):
            documents.append(
                {
                    "text": f"{name} syllabus, module {index}: {topic}.",
                    "metadata": {
                        "course": name,
                        "category": "Curriculum",
                        "module": f"Module {index}",
                        "source_name": "Provided Codenixia course catalog",
                    },
                }
            )
    return documents
