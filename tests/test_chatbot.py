import io
import os
import uuid
from types import SimpleNamespace

import pytest
from langchain_core.embeddings import Embeddings
from langchain_chroma import Chroma

os.environ["DATABASE_URL"] = "sqlite:///./test_business_assistant.db"

import src.chatbot as chatbot
from src.course_catalog import course_documents, find_course_name
from src.database import init_db
import src.knowledge_base as knowledge
from src.knowledge_base import (
    _document,
    _extract_document,
    _index_source,
    _local_retrieval,
    _query_with_history,
)


@pytest.fixture(autouse=True)
def allow_chat_requests(monkeypatch):
    init_db()
    monkeypatch.setattr(chatbot, "chat_requests_in_last_minute", lambda session_id: 0)


def test_course_catalog_has_the_provided_fees_and_modules():
    documents = course_documents()
    data_science = [
        item["text"] for item in documents
        if item["metadata"].get("course") == "Data Science"
    ]

    assert any("INR 45,000" in text for text in data_science)
    assert any("module 6" in text and "Capstone Project" in text for text in data_science)


def test_follow_up_question_uses_previous_course():
    history = [
        {"role": "user", "content": "Tell me about Data Science"},
        {"role": "assistant", "content": "It is a six-month course."},
    ]

    assert _query_with_history("What is its fee?", history) == (
        "Data Science. What is its fee?"
    )
    assert find_course_name("How much are Data Science fees?") == "Data Science"
    assert find_course_name("Tell me about analytics") == "Data Analytics"
    assert find_course_name("डेटा साइंस की अवधि कितनी है?") == "Data Science"


def test_course_discovery_and_comparison_stay_with_requested_courses():
    available = _local_retrieval("What courses are available?")
    compared = _local_retrieval("Compare Data Science and AI/ML")
    unknown = _local_retrieval("What are Full Stack course fees?")
    hindi = _local_retrieval("डेटा साइंस की अवधि कितनी है?")

    assert {item.metadata["course"] for item in available} >= {
        "Data Science",
        "Cybersecurity",
    }
    assert {item.metadata["course"] for item in compared} == {
        "Data Science",
        "AI/ML",
    }
    assert unknown == []
    assert any("6 Months" in item.page_content for item in hindi)


def test_text_and_csv_documents_are_extracted():
    text = _extract_document("notes.txt", b"Course duration: six months.")
    csv_docs = _extract_document(
        "fees.csv",
        b'Course,Fees\r\nData Science,"INR 45,000"\r\n',
    )

    assert "six months" in text[0].page_content
    assert "Data Science" in csv_docs[0].page_content


def test_word_spreadsheet_and_presentation_tables_are_extracted():
    from docx import Document as WordDocument
    from openpyxl import Workbook
    from pptx import Presentation
    from pptx.util import Inches

    word = WordDocument()
    word.add_table(rows=1, cols=1).cell(0, 0).text = "Word syllabus table"
    word_buffer = io.BytesIO()
    word.save(word_buffer)

    workbook = Workbook()
    workbook.active.append(["Excel syllabus table"])
    workbook_buffer = io.BytesIO()
    workbook.save(workbook_buffer)

    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    table = slide.shapes.add_table(
        1, 1, Inches(1), Inches(1), Inches(3), Inches(1)
    ).table
    table.cell(0, 0).text = "PowerPoint syllabus table"
    presentation_buffer = io.BytesIO()
    presentation.save(presentation_buffer)

    word_docs = _extract_document("course.docx", word_buffer.getvalue())
    excel_docs = _extract_document("course.xlsx", workbook_buffer.getvalue())
    powerpoint_docs = _extract_document(
        "course.pptx", presentation_buffer.getvalue()
    )

    assert "Word syllabus table" in word_docs[0].page_content
    assert "Excel syllabus table" in excel_docs[0].page_content
    assert "PowerPoint syllabus table" in powerpoint_docs[0].page_content


def test_reindexing_same_source_replaces_without_duplicate_chunks(monkeypatch):
    class Collection:
        def __init__(self):
            self.ids = {}

        def get(self, where):
            return {"ids": list(self.ids)}

    class VectorStore:
        def __init__(self):
            self._collection = Collection()

        def add_documents(self, documents, ids):
            self._collection.ids.update(dict.fromkeys(ids))

        def delete(self, ids):
            for item in ids:
                self._collection.ids.pop(item, None)

    store = VectorStore()
    monkeypatch.setattr(knowledge, "_get_embeddings", lambda: object())
    monkeypatch.setattr(knowledge, "_get_vector_store", lambda: store)
    docs = [_document("Data Science course fees: INR 45,000.", {"course": "Data Science"})]

    first = _index_source("test.txt", "upload:test.txt", docs, "same-hash")
    second = _index_source("test.txt", "upload:test.txt", docs, "same-hash")

    assert first["chunk_count"] == 1
    assert second["status"] == "indexed"
    assert len(store._collection.ids) == 1


def test_chroma_index_persists_and_reopens(tmp_path, monkeypatch):
    class TestEmbeddings(Embeddings):
        def embed_documents(self, texts):
            return [
                [float(len(text)), float(text.casefold().count("data")), float(text.casefold().count("fees"))]
                for text in texts
            ]

        def embed_query(self, text):
            return [
                float(len(text)),
                float(text.casefold().count("data")),
                float(text.casefold().count("fees")),
            ]

    embedding = TestEmbeddings()
    collection_name = "test_course_knowledge"
    store = Chroma(
        collection_name=collection_name,
        persist_directory=str(tmp_path),
        embedding_function=embedding,
    )
    monkeypatch.setattr(knowledge, "_get_embeddings", lambda: embedding)
    monkeypatch.setattr(knowledge, "_get_vector_store", lambda: store)
    document = _document(
        "Data Science fees are INR 45,000.",
        {"course": "Data Science"},
    )

    _index_source(
        "persistent.txt",
        "upload:persistent.txt",
        [document],
        "persistent-content",
        str(tmp_path / "persistent.txt"),
    )
    reopened = Chroma(
        collection_name=collection_name,
        persist_directory=str(tmp_path),
        embedding_function=embedding,
    )

    assert reopened._collection.count() == 1
    assert "Data Science" in reopened.similarity_search("Data Science fees", k=1)[0].page_content


def test_answer_uses_retrieved_excerpt_and_source(monkeypatch):
    document = SimpleNamespace(
        page_content="Data Science fees are INR 45,000.",
        metadata={
            "course": "Data Science",
            "module": "Overview",
            "source_name": "Provided course catalog",
        },
    )
    monkeypatch.setattr(chatbot, "retrieve_course_context", lambda question, history: [document])
    monkeypatch.setattr(chatbot, "_get_model", lambda: None)
    monkeypatch.setattr(chatbot, "record_chat_interaction", lambda *args, **kwargs: None)
    monkeypatch.setattr(chatbot, "log_activity", lambda *args, **kwargs: None)

    answer = chatbot.answer_question("What are the Data Science fees?")

    assert "INR 45,000" in answer
    assert "Provided course catalog" in answer


def test_answer_extracts_plain_text_from_provider_content_blocks(monkeypatch):
    document = SimpleNamespace(
        page_content="Data Science runs for six months.",
        metadata={"course": "Data Science", "source_name": "Provided course catalog"},
    )

    class Model:
        def invoke(self, messages):
            assert "use English, Hindi, or Hinglish" in messages[0].content
            assert "write natural Hindi in Latin script" in messages[0].content
            return SimpleNamespace(
                content=[
                    {
                        "type": "text",
                        "text": "Data Science runs for six months.",
                        "extras": {"signature": "provider-internal-signature"},
                    }
                ]
            )

    monkeypatch.setattr(
        chatbot, "retrieve_course_context", lambda question, history: [document]
    )
    monkeypatch.setattr(chatbot, "_get_model", lambda: Model())
    monkeypatch.setattr(chatbot, "record_chat_interaction", lambda *args, **kwargs: None)
    monkeypatch.setattr(chatbot, "log_activity", lambda *args, **kwargs: None)

    answer = chatbot.answer_question("How long is Data Science?")

    assert answer.startswith("Data Science runs for six months.")
    assert "provider-internal-signature" not in answer
    assert "'type': 'text'" not in answer


def test_end_to_end_local_answer_uses_course_catalog(monkeypatch):
    monkeypatch.setattr(knowledge, "_get_embeddings", lambda: None)
    monkeypatch.setattr(chatbot, "_get_model", lambda: None)

    answer = chatbot.answer_question(
        "How much are Data Science fees?",
        conversation_id=uuid.uuid4().hex,
    )

    assert "INR 45,000" in answer
    assert "Provided Codenixia course catalog" in answer


def test_answer_does_not_invent_when_retrieval_is_empty(monkeypatch):
    monkeypatch.setattr(chatbot, "retrieve_course_context", lambda question, history: [])
    monkeypatch.setattr(chatbot, "_get_model", lambda: None)
    monkeypatch.setattr(chatbot, "record_chat_interaction", lambda *args, **kwargs: None)
    monkeypatch.setattr(chatbot, "log_activity", lambda *args, **kwargs: None)

    answer = chatbot.answer_question("What are the undisclosed course fees?")

    assert "couldn't find this information" in answer
    assert "INR" not in answer


def test_analytics_question_redacts_contact_details(monkeypatch):
    recorded = {}
    monkeypatch.setattr(chatbot, "retrieve_course_context", lambda question, history: [])
    monkeypatch.setattr(chatbot, "_get_model", lambda: None)
    monkeypatch.setattr(
        chatbot,
        "record_chat_interaction",
        lambda question, *args, **kwargs: recorded.update(question=question),
    )
    monkeypatch.setattr(chatbot, "log_activity", lambda *args, **kwargs: None)

    chatbot.answer_question("Email me at person@example.com or call 9876543210")

    assert "person@example.com" not in recorded["question"]
    assert "9876543210" not in recorded["question"]


def test_chat_rate_limit_stops_generation(monkeypatch):
    monkeypatch.setattr(chatbot, "chat_requests_in_last_minute", lambda session_id: 20)
    def fail_retrieval(*args, **kwargs):
        raise AssertionError("Retrieval should not run when chat is rate limited.")

    monkeypatch.setattr(chatbot, "retrieve_course_context", fail_retrieval)
    monkeypatch.setattr(chatbot, "log_activity", lambda *args, **kwargs: None)

    answer = chatbot.answer_question("Tell me about Data Science", conversation_id="session")

    assert "chat limit" in answer


@pytest.mark.parametrize(
    "question",
    [
        "Can I get counselling?",
        "I need help with enrollment.",
        "Can someone help me with course pricing?",
        "I would like more information from the team.",
        "What is the admissions email address?",
        "How do I get in touch with the team?",
        "Can I speak with the admissions team?",
    ],
)
def test_contact_intent_shows_contact_cta(question):
    assert chatbot.should_show_contact_cta(question, "Here is the course information.")


def test_contact_cta_is_not_shown_for_routine_course_question():
    assert not chatbot.should_show_contact_cta(
        "What are the Data Science fees?",
        "Data Science fees are INR 45,000.",
    )
    assert chatbot.should_show_contact_cta(
        "What are the Data Science fees?",
        "The team can help confirm current pricing.",
    )
    assert chatbot.should_show_contact_cta(
        "What are the Data Science fees?",
        "For further details, contact the team.",
    )
