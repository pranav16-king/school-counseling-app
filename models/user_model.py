from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from . import db

users = db["users"]
students = db["students"]
feedback = db["feedback"]

def create_user(name, email, password, role="student"):
    if users.find_one({"email": email}):
        return None, "Email already registered"
    pw_hash = generate_password_hash(password)
    user = {
        "name": name,
        "email": email.lower().strip(),
        "password": pw_hash,
        "role": role,
        "created_at": datetime.utcnow(),
    }
    result = users.insert_one(user)
    return str(result.inserted_id), None

def verify_user(email, password):
    user = users.find_one({"email": email.lower().strip()})
    if user and check_password_hash(user["password"], password):
        return user
    return None

def upsert_student_profile(user_id, profile):
    students.update_one(
        {"user_id": user_id},
        {"$set": {**profile, "user_id": user_id}},
        upsert=True
    )
    return students.find_one({"user_id": user_id})

def get_student_profile(user_id):
    return students.find_one({"user_id": user_id})

def list_students():
    # returns lightweight list for counselor/admin view
    cur = students.aggregate([
        {"$lookup": {
            "from": "users",
            "localField": "user_id",
            "foreignField": "_id",
            "as": "user"
        }},
        {"$project": {
            "name": {"$first": "$user.name"},
            "email": {"$first": "$user.email"},
            "goals": 1,
            "interests": 1,
            "skills": 1,
            "progress": 1
        }}
    ])
    return list(cur)

def add_feedback(student_user_id, counselor_email, note):
    doc = {
        "student_user_id": student_user_id,
        "counselor_email": counselor_email,
        "note": note,
        "created_at": datetime.utcnow(),
    }
    feedback.insert_one(doc)

def get_feedback(student_user_id):
    return list(feedback.find({"student_user_id": student_user_id}).sort("created_at", -1))
