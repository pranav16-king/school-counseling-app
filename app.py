import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from dotenv import load_dotenv
from bson import ObjectId
from werkzeug.utils import secure_filename
from database import db
from models.user_model import create_user, verify_user, upsert_student_profile, get_student_profile, list_students, add_feedback, get_feedback

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# -----------------------
# Helpers
# -----------------------
def login_required(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

def role_required(*roles):
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def wrapper(*args, **kwargs):
            u = session.get("user")
            if not u or u.get("role") not in roles:
                flash("You are not authorized to access this page.", "error")
                return redirect(url_for("dashboard"))
            return f(*args, **kwargs)
        return wrapper
    return decorator

# -----------------------
# Routes
# -----------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        email = request.form.get("email","").strip()
        password = request.form.get("password","")
        role = request.form.get("role","student")
        uid, err = create_user(name, email, password, role)
        if err:
            flash(err, "error")
            return redirect(url_for("signup"))
        flash("Account created! Please login.", "success")
        return redirect(url_for("login"))
    return render_template("signup.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip()
        password = request.form.get("password","")
        user = verify_user(email, password)
        if user:
            # Convert ObjectId to string for session
            user["_id"] = str(user["_id"])
            session["user"] = {"_id": user["_id"], "name": user["name"], "email": user["email"], "role": user["role"]}
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid credentials", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("index"))

@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    u = session["user"]
    profile = get_student_profile(ObjectId(u["_id"])) if u["role"] == "student" else None

    # Handle profile updates from student
    if request.method == "POST" and u["role"] == "student":
        form = request.form
        profile_data = {
            "interests": [s.strip() for s in form.get("interests","").split(",") if s.strip()],
            "skills": [s.strip() for s in form.get("skills","").split(",") if s.strip()],
            "goals": form.get("goals","").strip(),
            "progress": int(form.get("progress","0") or 0)
        }
        upsert_student_profile(ObjectId(u["_id"]), profile_data)
        flash("Profile updated!", "success")
        return redirect(url_for("dashboard"))

    students_data = list_students() if u["role"] in ("counselor","admin") else None
    return render_template("dashboard.html", user=u, profile=profile, students=students_data)

@app.route("/resume", methods=["GET","POST"])
@login_required
def resume():
    u = session["user"]
    analysis = None
    filename = None
    if request.method == "POST":
        if "resume" not in request.files:
            flash("No file part", "error")
            return redirect(url_for("resume"))
        f = request.files["resume"]
        if f.filename == "":
            flash("No selected file", "error")
            return redirect(url_for("resume"))
        filename = secure_filename(f.filename)
        path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        f.save(path)

        # Simple keyword analysis
        with open(path, "rb") as fh:
            content = fh.read().decode(errors="ignore").lower()
        keywords = {
            "python": content.count("python"),
            "java": content.count("java"),
            "javascript": content.count("javascript"),
            "flask": content.count("flask"),
            "django": content.count("django"),
            "communication": content.count("communication"),
            "leadership": content.count("leadership"),
            "teamwork": content.count("team"),
            "sql": content.count("sql"),
            "mongodb": content.count("mongodb")
        }
        # Very naive 'score'
        score = sum(min(v, 5) for v in keywords.values()) * 2
        suggestions = []
        if keywords["python"] == 0: suggestions.append("Add Python projects/experience.")
        if keywords["communication"] == 0: suggestions.append("Mention communication skills with examples.")
        if keywords["teamwork"] == 0: suggestions.append("Include teamwork or collaboration experiences.")
        if keywords["sql"] == 0 and keywords["mongodb"] == 0: suggestions.append("Add database experience (SQL/MongoDB).")

        analysis = {"keywords": keywords, "score": score, "suggestions": suggestions, "filename": filename}

    return render_template("resume.html", user=u, analysis=analysis, filename=filename)

@app.route("/uploads/<path:fname>")
@login_required
def serve_upload(fname):
    return send_from_directory(app.config["UPLOAD_FOLDER"], fname)

@app.route("/analytics")
@login_required
def analytics():
    u = session["user"]
    # Minimal example data for charts (would be DB-driven in a full build)
    profile = get_student_profile(ObjectId(u["_id"])) if u["role"] == "student" else None
    data = {
        "progress": profile.get("progress", 30) if profile else 50,
        "skills_count": len(profile.get("skills", [])) if profile else 3,
        "events_attended": 2,
        "assessments_done": 1
    }
    return render_template("analytics.html", user=u, data=data)

@app.route("/contact")
def contact():
    return render_template("contact.html")

if __name__ == "__main__":
    app.run(debug=True)
