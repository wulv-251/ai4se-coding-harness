import os
import json
from flask import Flask, render_template, request, jsonify
from harness.agent import Agent
from harness.llm_provider import MockProvider, DeepSeekProvider
from harness.guardrails import check

app = Flask(__name__)
CRED_FILE = os.path.expanduser("~/.my-coding-agent/credentials.enc")


def get_llm():
    api_key = load_key()
    if api_key:
        return DeepSeekProvider(api_key=api_key)
    return MockProvider()


def load_key():
    if not os.path.exists(CRED_FILE):
        return None
    try:
        from cryptography.fernet import Fernet
        with open(CRED_FILE, "rb") as f:
            return Fernet(os.environ["FERNET_KEY"].encode()).decrypt(f.read()).decode()
    except Exception:
        return None


def save_key(api_key: str):
    os.makedirs(os.path.dirname(CRED_FILE), exist_ok=True)
    from cryptography.fernet import Fernet
    key = Fernet.generate_key()
    os.environ["FERNET_KEY"] = key.decode()
    with open(CRED_FILE, "wb") as f:
        f.write(Fernet(key).encrypt(api_key.encode()))


def clear_key():
    if os.path.exists(CRED_FILE):
        os.remove(CRED_FILE)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json()
    user_input = data.get("message", "")
    agent = Agent(llm=get_llm())
    result = agent.run(user_input)
    return jsonify(result)


@app.route("/api/check_command", methods=["POST"])
def api_check():
    data = request.get_json()
    action = {"action": "execute_shell", "command": data.get("command", "")}
    return jsonify(check(action))


@app.route("/settings")
def settings():
    has_key = os.path.exists(CRED_FILE)
    return render_template("settings.html", has_key=has_key)


@app.route("/api/key", methods=["POST", "DELETE"])
def api_key():
    if request.method == "POST":
        data = request.get_json()
        save_key(data.get("api_key", ""))
        return jsonify({"status": "saved"})
    else:
        clear_key()
        return jsonify({"status": "cleared"})


@app.route("/api/key/status")
def api_key_status():
    return jsonify({"configured": os.path.exists(CRED_FILE)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
