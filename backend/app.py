from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from flask import session
from flask import Flask, request, jsonify, send_from_directory, render_template
from flask_cors import CORS
from pathlib import Path
import secrets, hashlib, json, base64, mimetypes, time
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from werkzeug.utils import secure_filename

BASE = Path(__file__).resolve().parent
STORAGE = Path(os.environ.get("STORAGE_DIR", str(BASE)))
UPLOADS = STORAGE / "uploads"
ENCRYPTED = STORAGE / "encrypted"
CERTS = STORAGE / "certificates"
DATA = STORAGE / "data"
LEDGER = DATA / "ledger.json"
FRONTEND = BASE.parent / "frontend"

for p in (UPLOADS, ENCRYPTED, CERTS, DATA):
    p.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
CORS(app)

MAX_MB = 100
ALLOWED = {
    "png","jpg","jpeg","gif","webp","pdf","txt","doc","docx",
    "mp4","webm","mov","mkv","avi","ppt","pptx","xls","xlsx"
}

def load_ledger():
    if not LEDGER.exists():
        return []
    try:
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    except Exception:
        return []

def save_ledger(items):
    LEDGER.write_text(json.dumps(items, indent=2), encoding="utf-8")

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def add_ledger(event, file_id, details):
    chain = load_ledger()
    previous = chain[-1]["hash"] if chain else "0"*64
    record = {
        "index": len(chain),
        "timestamp": int(time.time()),
        "event": event,
        "file_id": file_id,
        "details": details,
        "previous_hash": previous
    }
    record["hash"] = sha256(json.dumps(record, sort_keys=True).encode())
    chain.append(record)
    save_ledger(chain)
    return record

def encrypt_bytes(data):
    key = AESGCM.generate_key(bit_length=256)
    nonce = secrets.token_bytes(12)
    ciphertext = AESGCM(key).encrypt(nonce, data, None)
    return key, nonce, ciphertext

def decrypt_bytes(key, nonce, ciphertext):
    return AESGCM(key).decrypt(nonce, ciphertext, None)

def b64(b):
    return base64.urlsafe_b64encode(b).decode()

def allowed_file(name):
    return "." in name and name.rsplit(".", 1)[1].lower() in ALLOWED

def make_certificate(file_id, original_name, file_hash, extension):
    cert = {
        "certificate_id": "CERT-" + secrets.token_hex(8).upper(),
        "file_id": file_id,
        "original_filename": original_name,
        "extension": extension,
        "sha256": file_hash,
        "issued_at": int(time.time()),
        "issuer": "Secure Protection"
    }
    path = CERTS / f"{file_id}.json"
    path.write_text(json.dumps(cert, indent=2), encoding="utf-8")
    return cert

@app.route("/")
def home():
    return send_from_directory(FRONTEND, "index.html")

@app.route("/<path:path>")
def frontend_files(path):
    target = FRONTEND / path
    if target.exists() and target.is_file():
        return send_from_directory(FRONTEND, path)
    return send_from_directory(FRONTEND, "index.html")

@app.post("/api/upload")
def upload():
    if "file" not in request.files:
        return jsonify(error="No file selected"), 400
    f = request.files["file"]
    password = request.form.get("password", "").strip()
    if not f.filename:
        return jsonify(error="No filename"), 400
    if not allowed_file(f.filename):
        return jsonify(error="Unsupported file format"), 400
    if not password:
        return jsonify(error="Password is required"), 400

    data = f.read()
    if len(data) > MAX_MB * 1024 * 1024:
        return jsonify(error=f"File is larger than {MAX_MB} MB"), 413

    file_id = "SV-" + secrets.token_hex(8).upper()
    ext = Path(secure_filename(f.filename)).suffix.lower()
    stored_name = file_id + ext

    original_hash = sha256(data)
    key, nonce, ciphertext = encrypt_bytes(data)

    # Key is stored separately for this demo. In production use a KMS/HSM.
    package = {
        "file_id": file_id,
        "original_name": secure_filename(f.filename),
        "extension": ext,
        "nonce": b64(nonce),
        "key": b64(key),
        "ciphertext": b64(ciphertext),
        "password_hash": hashlib.sha256(password.encode()).hexdigest(),
        "original_hash": original_hash,
        "mime": mimetypes.guess_type(f.filename)[0] or "application/octet-stream"
    }
    (ENCRYPTED / f"{file_id}.json").write_text(json.dumps(package), encoding="utf-8")

    cert = make_certificate(file_id, f.filename, original_hash, ext)
    add_ledger("UPLOAD", file_id, {"sha256": original_hash, "format": ext})

    return jsonify(
        success=True,
        file_id=file_id,
        certificate=cert,
        share_url=f"/view.html?id={file_id}"
    )

def get_package(file_id):
    p = ENCRYPTED / f"{file_id}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))

@app.post("/api/open")
def open_file():
    payload = request.get_json(silent=True) or {}
    file_id = payload.get("file_id", "")
    password = payload.get("password", "")
    package = get_package(file_id)
    if not package:
        return jsonify(error="File not found"), 404

    if hashlib.sha256(password.encode()).hexdigest() != package["password_hash"]:
        add_ledger("FAILED_PASSWORD", file_id, {})
        return jsonify(error="Incorrect password"), 401

    try:
        key = base64.urlsafe_b64decode(package["key"])
        nonce = base64.urlsafe_b64decode(package["nonce"])
        ciphertext = base64.urlsafe_b64decode(package["ciphertext"])
        data = decrypt_bytes(key, nonce, ciphertext)
    except Exception:
        return jsonify(error="Unable to decrypt file"), 500

    add_ledger("VIEW", file_id, {})
    return jsonify(
        success=True,
        file_id=file_id,
        filename=package["original_name"],
        mime=package["mime"],
        data=base64.b64encode(data).decode()
    )

@app.post("/api/verify")
def verify():
    if "file" not in request.files:
        return jsonify(error="Verification file is required"), 400
    f = request.files["file"]
    file_id = request.form.get("file_id", "").strip()
    if not file_id:
        return jsonify(error="File ID is required"), 400

    package = get_package(file_id)
    cert_path = CERTS / f"{file_id}.json"
    if not package or not cert_path.exists():
        return jsonify(status="UNVERIFIED", message="No registered original was found for this ID.")

    submitted = f.read()
    submitted_hash = sha256(submitted)
    original_hash = package["original_hash"]
    exact = submitted_hash == original_hash
    format_match = Path(f.filename).suffix.lower() == package["extension"]

    add_ledger("VERIFY", file_id, {
        "submitted_sha256": submitted_hash,
        "exact_match": exact,
        "format_match": format_match
    })

    if exact:
        status = "AUTHENTIC"
        message = "The submitted file exactly matches the registered original."
    else:
        status = "MODIFIED_OR_UNVERIFIED"
        message = "The submitted file does not match the registered original."

    return jsonify(
        status=status,
        message=message,
        file_id=file_id,
        submitted_sha256=submitted_hash,
        registered_sha256=original_hash,
        format_match=format_match
    )

@app.get("/api/certificate/<file_id>")
def certificate(file_id):
    p = CERTS / f"{file_id}.json"
    if not p.exists():
        return jsonify(error="Certificate not found"), 404
    return jsonify(json.loads(p.read_text(encoding="utf-8")))

@app.get("/api/ledger")
def ledger():
    return jsonify(load_ledger())



# =========================================================
# SECURE PROTECTION USER AUTHENTICATION
# =========================================================

USER_DATABASE = str(STORAGE / "secure_protection.db")


def init_user_database():

    conn = sqlite3.connect(USER_DATABASE)

    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


init_user_database()


# =========================================================
# REGISTER API
# =========================================================

@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True)

    if not data:

        return jsonify({
            "error": "Invalid request data"
        }), 400


    name = str(
        data.get("name", "")
    ).strip()


    email = str(
        data.get("email", "")
    ).strip().lower()


    password = str(
        data.get("password", "")
    )


    if not name:

        return jsonify({
            "error": "Full name is required"
        }), 400


    if not email:

        return jsonify({
            "error": "Email address is required"
        }), 400


    if not password:

        return jsonify({
            "error": "Password is required"
        }), 400


    if len(password) < 6:

        return jsonify({
            "error": "Password must contain at least 6 characters"
        }), 400


    password_hash = generate_password_hash(
        password
    )


    try:

        conn = sqlite3.connect(
            USER_DATABASE
        )

        cursor = conn.cursor()


        cursor.execute("""
            INSERT INTO users
            (name, email, password)
            VALUES (?, ?, ?)
        """, (
            name,
            email,
            password_hash
        ))


        conn.commit()
        conn.close()


        return jsonify({
            "success": True,
            "message": "Account created successfully"
        }), 201


    except sqlite3.IntegrityError:

        return jsonify({
            "error": "An account with this email already exists"
        }), 409


    except Exception as error:

        print(
            "REGISTER ERROR:",
            error
        )


        return jsonify({
            "error": "Registration failed"
        }), 500



# =========================================================
# LOGIN API
# =========================================================

@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)


    if not data:

        return jsonify({
            "error": "Invalid request data"
        }), 400


    email = str(
        data.get("email", "")
    ).strip().lower()


    password = str(
        data.get("password", "")
    )


    if not email or not password:

        return jsonify({
            "error": "Email and password are required"
        }), 400


    conn = sqlite3.connect(
        USER_DATABASE
    )

    cursor = conn.cursor()


    cursor.execute("""
        SELECT id, name, email, password
        FROM users
        WHERE email = ?
    """, (email,))


    user = cursor.fetchone()

    conn.close()


    if user is None:

        return jsonify({
            "error": "Invalid email or password"
        }), 401


    user_id = user[0]
    user_name = user[1]
    user_email = user[2]
    password_hash = user[3]


    if not check_password_hash(
        password_hash,
        password
    ):

        return jsonify({
            "error": "Invalid email or password"
        }), 401


    session["user_id"] = user_id
    session["user_name"] = user_name
    session["user_email"] = user_email


    return jsonify({

        "success": True,

        "message": "Login successful",

        "user": {
            "id": user_id,
            "name": user_name,
            "email": user_email
        }

    })


# =========================================================
# LOGOUT API
# =========================================================

@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully"
    })



if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "").lower() == "true"
    )



