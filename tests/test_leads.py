import os
import uuid
os.environ["DATABASE_URL"] = "sqlite:///./test_business_assistant.db"
from src.database import init_db, SessionLocal, Lead
from src.leads import create_lead, update_lead_status

def test_create_and_update_lead(monkeypatch):
    import src.leads as lead_module
    monkeypatch.setattr(lead_module, "notify_new_lead", lambda lead: False)
    init_db()
    lead_id = create_lead("Test User", "TEST@example.com", interest="Python")
    assert lead_id > 0
    with SessionLocal() as db:
        lead = db.get(Lead, lead_id)
        assert lead.email == "test@example.com"
    update_lead_status(lead_id, "contacted")
    with SessionLocal() as db:
        assert db.get(Lead, lead_id).status == "contacted"

def test_identical_recent_lead_submission_is_not_duplicated(monkeypatch):
    import src.leads as lead_module
    monkeypatch.setattr(lead_module, "notify_new_lead", lambda lead: False)
    init_db()
    email = f"duplicate-{uuid.uuid4().hex}@example.com"

    first_id = create_lead(
        "Repeat User",
        email,
        phone="1234567890",
        interest="Data Science",
        message="Please call me about the course.",
        source="Chatbot",
    )
    second_id = create_lead(
        "Repeat User",
        email,
        phone="1234567890",
        interest="Data Science",
        message="Please call me about the course.",
        source="Chatbot",
    )

    assert second_id == first_id
