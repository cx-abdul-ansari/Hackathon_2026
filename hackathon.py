from flask import Flask, request, jsonify, redirect
import os
import sqlite3
import requests
import jwt
import pickle
import subprocess
import random

app = Flask(__name__)

# Hardcoded secret (Vulnerability)
SECRET_KEY = "super-secret-key"

# DB connection
def get_db():
    return sqlite3.connect("test.db")


# -------------------------------
# 1. SQL Injection
# -------------------------------
@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username")
    password = request.form.get("password")

    conn = get_db()
    cursor = conn.cursor()

    # Vulnerable query
    query = "SELECT * FROM users WHERE username = '%s' AND password = '%s'" % (username, password)
    cursor.execute(query)

    user = cursor.fetchone()

    if user:
        token = jwt.encode({"user": username}, SECRET_KEY, algorithm="HS256")
        return jsonify({"token": token})
    return "Invalid credentials", 401


# -------------------------------
# 2. JWT Misconfiguration
# -------------------------------
@app.route("/profile")
def profile():
    token = request.headers.get("Authorization")

    # Vulnerable decode (no verification)
    decoded = jwt.decode(token, options={"verify_signature": False})

    user = decoded.get("user")
    return jsonify({"user": user})


# -------------------------------
# 3. IDOR (Insecure Direct Object Reference)
# -------------------------------
@app.route("/account")
def account():
    acc_id = request.args.get("id")
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM accounts WHERE id = " + acc_id)
    data = cursor.fetchone()

    return jsonify({"account": data})


# -------------------------------
# 4. Command Injection
# -------------------------------
@app.route("/ping")
def ping():
    ip = request.args.get("ip")

    # Vulnerable command execution
    os.system("ping " + ip)

    return "Ping executed"


# -------------------------------
# 5. SSRF + SSL Verification Disabled
# -------------------------------
@app.route("/fetch")
def fetch():
    url = request.args.get("url")

    # Vulnerable SSRF
    response = requests.get(url, verify=False)
    return response.text


# -------------------------------
# 6. Insecure Deserialization
# -------------------------------
@app.route("/deserialize")
def deserialize():
    data = request.args.get("data")

    # Vulnerable pickle usage
    obj = pickle.loads(bytes.fromhex(data))
    return str(obj)


# -------------------------------
# 7. File Upload + RCE
# -------------------------------
@app.route("/upload", methods=["POST"])
def upload():
    file = request.files["file"]

    filepath = "./uploads/" + file.filename
    file.save(filepath)

    # Dangerous execution
    if file.filename.endswith(".py"):
        exec(open(filepath).read())

    return "File uploaded"


# -------------------------------
# 8. Open Redirect
# -------------------------------
@app.route("/redirect")
def open_redirect():
    url = request.args.get("url")
    return redirect(url)


# -------------------------------
# 9. Weak Random Token
# -------------------------------
@app.route("/reset")
def reset():
    token = random.randint(100000, 999999)
    return jsonify({"reset_token": token})


# -------------------------------
# 10. Hardcoded Credentials Exposure
# -------------------------------
@app.route("/debug")
def debug():
    print("Secret key is:", SECRET_KEY)
    return "Debug info logged"


# -------------------------------
# Run App (Network Exposure)
# -------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)