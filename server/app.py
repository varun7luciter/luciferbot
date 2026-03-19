import os
import re
import sys

import bcrypt
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from pymongo import MongoClient
from pymongo.errors import ConfigurationError, ConnectionFailure

from luciter import LuciterAssistant

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")
if not os.path.exists(ENV_PATH):
    ENV_PATH = os.path.join(BASE_DIR, "..", ".env")
load_dotenv(ENV_PATH)

app = Flask(__name__)
allowed_origins = os.getenv(
    "CLIENT_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
).split(",")
CORS(app, resources={r"/*": {"origins": [o.strip() for o in allowed_origins if o.strip()]}})

MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "LuciterChat")

if not MONGO_URI:
    print("Error: MONGO_URI missing from .env file.")
    sys.exit(1)

try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    print("Connected to MongoDB successfully.")

    db = client.get_database(MONGO_DB_NAME)
    users_collection = db.get_collection("users")
    luciter_assistant = LuciterAssistant(db)
except ConfigurationError as exc:
    print(f"DNS Error: Your MONGO_URI hostname is likely incorrect. Error: {exc}")
    sys.exit(1)
except ConnectionFailure:
    print("Connection Error: Could not connect to MongoDB. Check your IP whitelist.")
    sys.exit(1)

def get_json_payload():
    data = request.get_json(silent=True)
    if isinstance(data, dict):
        return data
    return {}


def is_valid_email(value):
    return bool(EMAIL_REGEX.match(value or ""))


def to_password_bytes(stored_password):
    if isinstance(stored_password, bytes):
        return stored_password
    if isinstance(stored_password, str):
        return stored_password.encode("utf-8")
    return None


def verify_password(raw_password, stored_password):
    if not isinstance(raw_password, str) or not raw_password:
        return False
    password_hash = to_password_bytes(stored_password)
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(raw_password.encode("utf-8"), password_hash)
    except (TypeError, ValueError):
        return False

@app.route("/")
def home():
    return jsonify({"name": "Luciter API", "status": "ok"})

@app.route("/signup", methods=["POST"])
@app.route("/signin", methods=["POST"])
def signup():
    data = get_json_payload()
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    confirm = data.get("confirm_password") or ""

    if not all([name, email, password, confirm]):
        return jsonify({"error": "Fields missing"}), 400
    if not is_valid_email(email):
        return jsonify({"error": "Please provide a valid email address"}), 400
    if len(password) < MIN_PASSWORD_LENGTH:
        return jsonify({"error": "Password must be at least 8 characters long"}), 400
    if password != confirm:
        return jsonify({"error": "Passwords mismatch"}), 400
    if users_collection.find_one({"email": email}):
        return jsonify({"error": "Email exists"}), 400

    hashed_pw = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    users_collection.insert_one({"name": name, "email": email, "password": hashed_pw})
    return jsonify({"message": "User created"}), 201

@app.route("/login", methods=["POST"])
def login():
    data = get_json_payload()
    identifier = (data.get("email") or data.get("username") or "").strip().lower()
    password = data.get("password") or ""

    if not identifier or not password:
        return jsonify({"error": "Fields missing"}), 400

    if "@" in identifier:
        user = users_collection.find_one({"email": identifier})
    else:
        name_regex = {"$regex": f"^{re.escape(identifier)}$", "$options": "i"}
        user = users_collection.find_one({"$or": [{"name": name_regex}, {"email": identifier}]})

    if not user or not verify_password(password, user.get("password")):
        return jsonify({"error": "Invalid credentials"}), 401

    return jsonify({"message": "Login successful"})

@app.route("/chat", methods=["POST"])
def chat():
    data = get_json_payload()
    user_message = (data.get("message") or "").strip()
    session_id = (data.get("session_id") or "").strip() or None
    user_id = (data.get("user_id") or "").strip() or None
    dataset = data.get("dataset")
    metadata = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}

    if not user_message and not isinstance(dataset, (dict, str)):
        return jsonify({"response": "Empty message", "intent": "chat"}), 400
    if not user_message and dataset:
        user_message = "Analyze the attached dataset."

    try:
        result = luciter_assistant.process_message(
            message=user_message,
            session_id=session_id,
            user_id=user_id,
            dataset=dataset,
            metadata=metadata,
        )
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"response": str(exc), "intent": "chat"}), 400
    except RuntimeError as exc:
        return jsonify({"response": str(exc), "intent": "chat"}), 503
    except Exception as exc:
        print(f"Chat Error: {exc}")
        return jsonify({"response": "Server error", "intent": "chat"}), 500

if __name__ == "__main__":
    # Debug mode helps see changes in real-time
    # Disable the reloader to avoid WinError 10038 on Windows.
    app.run(host="0.0.0.0", port=10000, debug=True, use_reloader=False)
