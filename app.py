import os
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.utils import formatdate
from email import encoders
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()



from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename

# ---------- Config via env ----------
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "[email protected]")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "[email protected]")
SENDER_NAME = os.getenv("SENDER_NAME", "IJEMSS Submissions")

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))  # 465 SSL or 587 STARTTLS
SMTP_USERNAME = os.getenv("SMTP_USERNAME", SENDER_EMAIL)
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")      # Gmail App Password if Gmail
SMTP_USE_SSL = os.getenv("SMTP_USE_SSL", "true").lower() == "true"

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
ALLOWED_EXT = {".pdf", ".doc", ".docx"}
MAX_FILE_MB = float(os.getenv("MAX_FILE_MB", "15"))

os.makedirs(UPLOAD_DIR, exist_ok=True)

# ---------- App ----------
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = int(MAX_FILE_MB * 1024 * 1024)

@app.get("/")
def form_page():
    return render_template("submit.html")

def is_allowed(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXT

def send_email_smtp(to_addrs, subject, text_body, attachments=None, reply_to=None):
    msg = MIMEMultipart()
    msg["From"] = f"{SENDER_NAME} <{SENDER_EMAIL}>"
    msg["To"] = ", ".join(to_addrs) if isinstance(to_addrs, (list, tuple)) else str(to_addrs)
    msg["Date"] = formatdate(localtime=True)
    msg["Subject"] = subject
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.attach(MIMEText(text_body, "plain", "utf-8"))

    for path in attachments or []:
        part = MIMEBase("application", "octet-stream")
        with open(path, "rb") as f:
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f'attachment; filename="{Path(path).name}"')
        msg.attach(part)

    if SMTP_USE_SSL and SMTP_PORT == 465:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context) as server:
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_addrs, msg.as_string())
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls(context=ssl.create_default_context())
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.sendmail(SENDER_EMAIL, to_addrs, msg.as_string())

@app.post("/submit")
def submit():
    print("\n--- /submit received ---")
    print("Method:", request.method)
    print("Form keys:", list(request.form.keys()))
    print("author_name[]:", request.form.getlist("author_name[]"))
    print("author_email[]:", request.form.getlist("author_email[]"))
    print("author_mobile[]:", request.form.getlist("author_mobile[]"))
    print("author_institute[]:", request.form.getlist("author_institute[]"))
    print("Files keys:", list(request.files.keys()))
    mf = request.files.get("manuscript")
    print("manuscript present:", bool(mf), "filename:", (mf.filename if mf else None))
    print("------------------------\n")

    research_area = (request.form.get("research_area") or "").strip()
    country = (request.form.get("country") or "").strip()
    paper_title = (request.form.get("paper_title") or "").strip()
    abstract = (request.form.get("abstract") or "").strip()

    names = request.form.getlist("author_name[]")
    emails = request.form.getlist("author_email[]")
    mobiles = request.form.getlist("author_mobile[]")
    institutes = request.form.getlist("author_institute[]")

    authors = []
    max_len = max(len(names), len(emails), len(mobiles), len(institutes), 0)
    for i in range(max_len):
        authors.append({
            "name": (names[i] if i < len(names) else "").strip(),
            "email": (emails[i] if i < len(emails) else "").strip(),
            "mobile": (mobiles[i] if i < len(mobiles) else "").strip(),
            "institute": (institutes[i] if i < len(institutes) else "").strip(),
        })

    if not paper_title or not abstract:
        print("Validation failed: missing title/abstract")
        return jsonify({"ok": False, "error": "Missing required fields (title/abstract)"}), 400

    # Normalize, strip, and pick first non-empty email
    clean_emails = []
    for e in emails:
        try:
            s = str(e).strip()
        except Exception:
            s = ""
        if s:
            clean_emails.append(s)
    first_email = clean_emails[0] if clean_emails else ""
    print("Raw emails list:", emails)
    print("Clean emails list:", clean_emails)
    print("Computed first_email:", first_email)
    if not first_email:
        print("Validation failed: no author_email[] received")
        return jsonify({"ok": False, "error": "At least one author email is required"}), 400

    first_author_email = first_email
    first_author_name = (authors[0].get("name") or "Author") if authors else "Author"

    saved_paths = []
    file = request.files.get("manuscript")
    if file and file.filename:
        if not is_allowed(file.filename):
            print("Rejected file type:", file.filename)
            return jsonify({"ok": False, "error": "Unsupported file type"}), 400
        safe_name = secure_filename(file.filename)
        dest = os.path.join(UPLOAD_DIR, safe_name)
        file.save(dest)
        saved_paths.append(dest)
        if os.path.getsize(dest) > app.config["MAX_CONTENT_LENGTH"]:
            os.remove(dest)
            print("Rejected file size > MAX_CONTENT_LENGTH")
            return jsonify({"ok": False, "error": "File too large"}), 400

    author_lines = []
    for idx, a in enumerate(authors, start=1):
        if any([a["name"], a["email"], a["mobile"], a["institute"]]):
            author_lines.append(f"{idx}. {a['name']} | {a['email']} | {a['mobile']} | {a['institute']}")

    admin_body = (
        "New IJEMSS Submission\n\n"
        f"Research Area: {research_area}\n"
        f"Country: {country}\n"
        f"Paper Title: {paper_title}\n\n"
        f"Abstract:\n{abstract}\n\n"
        "Authors:\n" + ("\n".join(author_lines) if author_lines else "None") + "\n\n"
        f"Files: {', '.join(Path(p).name for p in saved_paths) if saved_paths else 'None'}\n"
    )

    try:
        print("Sending admin email to:", ADMIN_EMAIL, "reply_to:", first_author_email)
        send_email_smtp(
            to_addrs=ADMIN_EMAIL,
            subject=f"IJEMSS Submission: {paper_title}",
            text_body=admin_body,
            attachments=saved_paths,
            reply_to=first_author_email
        )

        thankyou_body = (
            f"Dear {first_author_name},\n\n"
            "Thank you for submitting your manuscript to the International Journal of Engineering Management and Social Sciences (IJEMSS).\n"
            f"Title: {paper_title}\n"
            "Our editorial team will review your submission and follow up via email.\n\n"
            "Regards,\nIJEMSS Editorial Office"
        )
        print("Sending thank-you to:", first_author_email)
        send_email_smtp(
            to_addrs=first_author_email,
            subject="IJEMSS: Thank you for your submission",
            text_body=thankyou_body
        )
    except Exception as e:
        print("Email send failed:", e)
        for p in saved_paths:
            if os.path.exists(p):
                os.remove(p)
        return jsonify({"ok": False, "error": f"Email send failed: {e}"}), 500

    print("Submission processed OK")
    return jsonify({"ok": True, "message": "Submission received"}), 200

if __name__ == "__main__":
    app.run(debug=True)
