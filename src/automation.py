import smtplib
from email.message import EmailMessage
from src.config import settings
from src.database import log_activity

def notify_new_lead(lead):
    """Send an SMTP notification when configured; always record workflow execution."""
    if not (settings.smtp_host and settings.smtp_username and settings.smtp_password
            and settings.notification_email and settings.sender_email):
        log_activity("Lead captured", f'Lead #{lead.id}: {lead.name} ({lead.email}); email skipped because SMTP is not configured.')
        return False
    msg = EmailMessage()
    msg["Subject"] = f"New website lead: {lead.name}"
    msg["From"] = settings.sender_email
    msg["To"] = settings.notification_email
    msg.set_content(
        f"New lead received\n\nName: {lead.name}\nEmail: {lead.email}\nPhone: {lead.phone}\n"
        f"Organization: {lead.organization}\nInterest: {lead.interest}\nMessage: {lead.message}\nLead ID: {lead.id}"
    )
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
            server.starttls()
            server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg)
        log_activity("Lead notification sent", f"Email notification sent for lead #{lead.id}.")
        return True
    except Exception as exc:
        log_activity("Email notification failed", f"Lead #{lead.id}: {type(exc).__name__}: {exc}")
        return False
