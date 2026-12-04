from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from src.database import SessionLocal, Activity, Lead, log_activity
from src.automation import notify_new_lead

def create_lead(name, email, phone="", organization="", interest="Other", message="", source="Website form"):
    normalized_email = email.strip().lower()
    normalized_message = message.strip()
    with SessionLocal() as db:
        existing = db.scalar(
            select(Lead)
            .where(
                Lead.email == normalized_email,
                Lead.phone == phone.strip(),
                Lead.interest == interest,
                Lead.message == normalized_message,
                Lead.source == source,
                Lead.status == "new",
            )
            .order_by(Lead.created_at.desc())
            .limit(1)
        )
        if existing:
            created_at = existing.created_at
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) - created_at < timedelta(hours=24):
                db.add(
                    Activity(
                        event="Duplicate lead prevented",
                        details=f"Repeated submission matched lead #{existing.id}.",
                    )
                )
                db.commit()
                return existing.id
        lead = Lead(name=name.strip(), email=normalized_email, phone=phone.strip(),
                    organization=organization.strip(), interest=interest,
                    message=normalized_message, source=source)
        db.add(lead)
        db.commit()
        db.refresh(lead)
        lead_id = lead.id
        # Keep the object values for the notification after the session closes.
        snapshot = {"id":lead.id,"name":lead.name,"email":lead.email,"phone":lead.phone,
                    "organization":lead.organization,"interest":lead.interest,"message":lead.message}
    from types import SimpleNamespace
    notify_new_lead(SimpleNamespace(**snapshot))
    return lead_id

def update_lead_status(lead_id, status):
    allowed = {"new","contacted","qualified","converted","closed"}
    if status not in allowed:
        raise ValueError("Invalid lead status")
    with SessionLocal() as db:
        lead = db.get(Lead, lead_id)
        if not lead:
            raise ValueError("Lead not found")
        old = lead.status
        lead.status = status
        db.commit()
    log_activity("Lead status changed", f"Lead #{lead_id}: {old} → {status}")
