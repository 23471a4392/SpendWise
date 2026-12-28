import os
import smtplib
from email.message import EmailMessage
from html import escape


def build_notification_digest(user, notifications: list) -> dict:
    """Build plain-text and HTML email digest from real SpendWise notifications."""
    unread = [n for n in notifications if not n.is_read]
    items = unread or notifications[:10]
    subject = f"SpendWise Digest: {len(unread)} unread alert(s)"

    if not items:
        text_body = f"Hi {user.full_name},\n\nYou have no pending financial alerts in SpendWise.\n"
        html_body = f"<p>Hi {escape(user.full_name)},</p><p>You have no pending financial alerts in SpendWise.</p>"
    else:
        lines = [f"Hi {user.full_name},", "", "Here is your SpendWise alert summary:", ""]
        html_items = []
        for n in items[:15]:
            lines.append(f"- [{n.type}] {n.title}: {n.message}")
            html_items.append(f"<li><strong>{escape(n.title)}</strong>: {escape(n.message)}</li>")
        text_body = "\n".join(lines)
        html_body = (
            f"<p>Hi {escape(user.full_name)},</p>"
            f"<p>Here is your SpendWise alert summary:</p>"
            f"<ul>{''.join(html_items)}</ul>"
        )

    return {
        "to": user.email,
        "subject": subject,
        "item_count": len(items),
        "unread_count": len(unread),
        "text_body": text_body,
        "html_body": html_body,
    }


def dispatch_digest_email(user, notifications: list) -> dict:
    digest = build_notification_digest(user, notifications)
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    if not smtp_host:
        return {**digest, "delivery_mode": "preview", "sent": False}

    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASSWORD", "")
    sender = os.getenv("SMTP_FROM", smtp_user or "noreply@spendwise.local")

    msg = EmailMessage()
    msg["Subject"] = digest["subject"]
    msg["From"] = sender
    msg["To"] = user.email
    msg.set_content(digest["text_body"])
    msg.add_alternative(digest["html_body"], subtype="html")

    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
        server.starttls()
        if smtp_user and smtp_pass:
            server.login(smtp_user, smtp_pass)
        server.send_message(msg)

    return {**digest, "delivery_mode": "smtp", "sent": True}
