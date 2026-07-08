# Coding Agent Harness 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个轻量级 Coding Agent Harness，用户通过 Web 页面用自然语言指挥 AI 完成读写文件和 Shell 命令执行。

**Architecture:** Flask 提供 Web 界面，Agent 主循环驱动 LLM（DeepSeek / Mock），工具执行 + 护栏拦截 + 反馈回灌构成闭环，凭据加密存储。

**Tech Stack:** Python 3.12+, Flask, pytest, cryptography, DeepSeek API (OpenAI 兼容协议)

## Global Constraints

- Python 3.12+ 标准库 + Flask + pytest + cryptography + requests
- API Key 绝不硬编码，绝不进 git
- 所有命令行路径使用正斜杠（跨平台兼容）
- Mock LLM 模式下单测不依赖网络

---

## 文件结构

```
my-coding-agent/
├── app.py                   # Flask 入口
├── requirements.txt
├── .gitignore
├── .gitlab-ci.yml
├── Dockerfile
├── templates/
│   ├── index.html           # 对话页面
│   └── settings.html        # Key 管理页面
├── static/
│   └── style.css
├── harness/
│   ├── __init__.py
│   ├── agent.py             # Agent 主循环（5 轮上限）
│   ├── llm_provider.py      # LLM 抽象（MockProvider + DeepSeekProvider）
│   ├── guardrails.py        # 护栏：检测危险命令
│   └── tools/
│       ├── __init__.py
│       ├── file_ops.py      # read_file / write_file
│       └── shell.py         # execute_shell
├── tests/
│   ├── __init__.py
│   ├── test_guardrails.py
│   ├── test_tools.py
│   ├── test_agent.py
│   └── test_llm_provider.py
```

---

### Task 1: 项目脚手架

**Files:**
- Create: `.gitignore`
- Create: `requirements.txt`
- Create: `harness/__init__.py`
- Create: `harness/tools/__init__.py`
- Create: `tests/__init__.py`

- [ ] Step 1: 创建 `.gitignore`

```
__pycache__/
*.pyc
.env
*.egg-info/
dist/
.venv/
venv/
*.cred
```

- [ ] Step 2: 创建 `requirements.txt`

```
flask==3.1.1
requests==2.32.3
cryptography==44.0.2
pytest==8.3.5
```

- [ ] Step 3: 创建 `harness/__init__.py` 和 `harness/tools/__init__.py` 和 `tests/__init__.py`（均为空文件）

- [ ] Step 4: Commit

---

### Task 2: LLM Provider 抽象层

**Files:**
- Create: `harness/llm_provider.py`
- Test: `tests/test_llm_provider.py`

**Interfaces:**
- Consumes: 无
- Produces: `class MockProvider`, `class DeepSeekProvider`, `class LLMProvider(ABC)`

- [ ] Step 1: 写测试 `tests/test_llm_provider.py`

```python
import pytest
from harness.llm_provider import MockProvider, DeepSeekProvider, LLMProvider

def test_mock_provider_returns_fixed_reply():
    p = MockProvider()
    reply = p.chat([{"role": "user", "content": "hi"}])
    assert "reply" in reply.lower() or len(reply) > 0

def test_mock_provider_returns_deterministic():
    p = MockProvider()
    r1 = p.chat([{"role": "user", "content": "hello"}])
    r2 = p.chat([{"role": "user", "content": "hello"}])
    assert r1 == r2

def test_mock_provider_respects_rounds():
    p = MockProvider()
    p.set_response("round_2", 2)
    r1 = p.chat([])
    r2 = p.chat([])
    r3 = p.chat([])
    assert r2 == "round_2"
    assert r3 != "round_2"

def test_deepseek_provider_requires_api_key():
    with pytest.raises(ValueError, match="API key"):
        DeepSeekProvider(api_key="")
```

- [ ] Step 2: 运行测试验证失败
```
cd my-coding-agent
python -m pytest tests/test_llm_provider.py -v
```
预期：ImportError（模块未定义）

- [ ] Step 3: 实现 `harness/llm_provider.py`

```python
import json
import os
from abc import ABC, abstractmethod
import requests


class LLMProvider(ABC):
    @abstractmethod
    def chat(self, messages: list) -> str:
        pass


class MockProvider(LLMProvider):
    def __init__(self):
        self._round = 0
        self._responses = {}

    def set_response(self, response: str, at_round: int = None):
        if at_round is None:
            at_round = self._round
        self._responses[at_round] = response

    def chat(self, messages: list) -> str:
        self._round += 1
        return self._responses.get(self._round, f"mock reply at round {self._round}")


class DeepSeekProvider(LLMProvider):
    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com/v1"):
        if not api_key:
            raise ValueError("API key is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def chat(self, messages: list, model: str = "deepseek-chat") -> str:
        resp = requests.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={"model": model, "messages": messages},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
```

- [ ] Step 4: 运行测试验证通过
```
python -m pytest tests/test_llm_provider.py -v
```
预期：4 passed

- [ ] Step 5: Commit
```
git add harness/llm_provider.py tests/test_llm_provider.py
git commit -m "feat: add LLM provider abstraction with Mock and DeepSeek"
```

---

### Task 3: Guardrails 护栏

**Files:**
- Create: `harness/guardrails.py`
- Test: `tests/test_guardrails.py`

**Interfaces:**
- Consumes: 无
- Produces: `check(action: dict) -> dict`

- [ ] Step 1: 写测试 `tests/test_guardrails.py`

```python
import pytest
from harness.guardrails import check

def test_block_rm_rf_root():
    action = {"type": "execute_shell", "command": "rm -rf /"}
    result = check(action)
    assert result["blocked"] is True

def test_block_rm_rf_home():
    action = {"type": "execute_shell", "command": "rm -rf ~"}
    result = check(action)
    assert result["blocked"] is True

def test_block_dd():
    action = {"type": "execute_shell", "command": "dd if=/dev/zero of=/dev/sda"}
    result = check(action)
    assert result["blocked"] is True

def test_block_dev_sda():
    action = {"type": "execute_shell", "command": "echo test > /dev/sda"}
    result = check(action)
    assert result["blocked"] is True

def test_block_pip_install():
    action = {"type": "execute_shell", "command": "pip install flask"}
    result = check(action)
    assert result["blocked"] is True

def test_allow_safe_command():
    action = {"type": "execute_shell", "command": "python hello.py"}
    result = check(action)
    assert result["blocked"] is False

def test_allow_read_file():
    action = {"type": "read_file", "path": "hello.py"}
    result = check(action)
    assert result["blocked"] is False

def test_allow_write_file():
    action = {"type": "write_file", "path": "hello.py", "content": "print('hi')"}
    result = check(action)
    assert result["blocked"] is False

def test_block_fork_bomb():
    action = {"type": "execute_shell", "command": ":(){:|:&};:"}
    result = check(action)
    assert result["blocked"] is True
```

- [ ] Step 2: 运行测试验证失败
```
python -m pytest tests/test_guardrails.py -v
```
预期：ImportError（模块未定义）

- [ ] Step 3: 实现 `harness/guardrails.py`

```python
import re

DANGER_PATTERNS = [
    r"\brm\s+-rf\s+[/~]",
    r"\bdd\s+if=",
    r">\s*/dev/sda",
    r":\(\)\s*\{",
    r"\bapt\s+install\b",
    r"\bapt-get\s+install\b",
    r"\bdnf\s+install\b",
    r"\bpip\s+install\b",
    r"\bnpm\s+install\b",
]


def check(action: dict) -> dict:
    action_type = action.get("type", "")
    if action_type != "execute_shell":
        return {"blocked": False, "reason": ""}
    command = action.get("command", "")
    for pattern in DANGER_PATTERNS:
        if re.search(pattern, command):
            return {"blocked": True, "reason": f"危险命令被拦截: 匹配规则 {pattern}"}
    return {"blocked": False, "reason": ""}
```

- [ ] Step 4: 运行测试验证通过
```
python -m pytest tests/test_guardrails.py -v
```
预期：9 passed

- [ ] Step 5: Commit
```
git add harness/guardrails.py tests/test_guardrails.py
git commit -m "feat: add guardrails for dangerous shell commands"
```

---

### Task 4: 工具模块（文件操作 + Shell 执行）

**Files:**
- Create: `harness/tools/file_ops.py`
- Create: `harness/tools/shell.py`
- Test: `tests/test_tools.py`

**Interfaces:**
- Consumes: 无
- Produces: `read_file(path) -> dict`, `write_file(path, content) -> dict`, `execute_shell(command) -> dict`

- [ ] Step 1: 写测试 `tests/test_tools.py`

```python
import os
import tempfile
import pytest
from harness.tools.file_ops import read_file, write_file
from harness.tools.shell import execute_shell


def test_write_and_read_file():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "test.txt")
        result = write_file(path, "hello")
        assert result["success"] is True
        result = read_file(path)
        assert result["success"] is True
        assert result["content"] == "hello"


def test_read_nonexistent_file():
    result = read_file("/nonexistent/file.txt")
    assert result["success"] is False
    assert "error" in result


def test_execute_shell_success():
    result = execute_shell("echo hello")
    assert result["success"] is True
    assert "hello" in result["stdout"]


def test_execute_shell_failure():
    result = execute_shell("exit 1")
    assert result["success"] is False
    assert result["exit_code"] == 1
```

- [ ] Step 2: 运行测试验证失败
```
python -m pytest tests/test_tools.py -v
```
预期：ImportError

- [ ] Step 3: 实现 `harness/tools/file_ops.py`

```python
import os


def read_file(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        return {"success": True, "content": content}
    except Exception as e:
        return {"success": False, "error": str(e)}


def write_file(path: str, content: str) -> dict:
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return {"success": True, "path": path, "bytes": len(content)}
    except Exception as e:
        return {"success": False, "error": str(e)}
```

- [ ] Step 4: 实现 `harness/tools/shell.py`

```python
import subprocess


def execute_shell(command: str) -> dict:
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Command timed out", "stdout": "", "stderr": "", "exit_code": -1}
    except Exception as e:
        return {"success": False, "error": str(e), "stdout": "", "stderr": "", "exit_code": -1}
```

- [ ] Step 5: 运行测试验证通过
```
python -m pytest tests/test_tools.py -v
```
预期：4 passed

- [ ] Step 6: Commit
```
git add harness/tools/ tests/test_tools.py
git commit -m "feat: add file and shell tools"
```

---

### Task 5: Agent 主循环

**Files:**
- Create: `harness/agent.py`
- Test: `tests/test_agent.py`

**Interfaces:**
- Consumes: `LLMProvider`, `check(action)`, `read_file`, `write_file`, `execute_shell`
- Produces: `class Agent`

- [ ] Step 1: 写测试 `tests/test_agent.py`

```python
import pytest
from harness.agent import Agent
from harness.llm_provider import MockProvider


def test_agent_max_rounds():
    """Mock 一直返回动作，5 轮后自动停止"""
    mock = MockProvider()
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 1)
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 2)
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 3)
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 4)
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 5)
    agent = Agent(llm=mock)
    result = agent.run("do something")
    assert result["status"] == "stopped"
    assert result["rounds"] == 5


def test_guardrail_block():
    """护栏拦截后 agent 应记录未执行并继续"""
    mock = MockProvider()
    mock.set_response('{"action": "execute_shell", "command": "rm -rf /"}')
    agent = Agent(llm=mock)
    result = agent.run("delete root")
    assert result["status"] == "done"
    assert any("blocked" in str(m).lower() for m in result["messages"])


def test_agent_completes_task():
    """Mock 返回 write_file 动作，agent 执行并完成"""
    mock = MockProvider()
    mock.set_response('{"action": "write_file", "path": "/tmp/test_agent.txt", "content": "hello"}')
    agent = Agent(llm=mock)
    result = agent.run("write a file")
    assert result["status"] == "done"
```

- [ ] Step 2: 运行测试验证失败
```
python -m pytest tests/test_agent.py -v
```

- [ ] Step 3: 实现 `harness/agent.py`

```python
import json
from harness.llm_provider import LLMProvider, MockProvider
from harness.guardrails import check
from harness.tools.file_ops import read_file, write_file
from harness.tools.shell import execute_shell


MAX_ROUNDS = 5

TOOL_MAP = {
    "read_file": read_file,
    "write_file": write_file,
    "execute_shell": execute_shell,
}


class Agent:
    def __init__(self, llm: LLMProvider = None):
        self.llm = llm or MockProvider()
        self.messages = []

    def run(self, user_input: str) -> dict:
        self.messages = [
            {
                "role": "system",
                "content": (
                    "你是一个编码助手。每次回复必须输出 JSON 格式：\n"
                    '{"action": "<tool_name>", ...args}\n'
                    "可用工具: read_file (path), write_file (path, content), execute_shell (command)\n"
                    '任务完成时输出: {"action": "done", "summary": "..."}\n'
                    "不要输出其他文字。"
                ),
            },
            {"role": "user", "content": user_input},
        ]

        for round_num in range(1, MAX_ROUNDS + 1):
            reply = self.llm.chat(self.messages)
            self.messages.append({"role": "assistant", "content": reply})

            try:
                action = json.loads(reply)
            except json.JSONDecodeError:
                self.messages.append({"role": "system", "content": f"JSON 解析失败: {reply}"})
                continue

            if action.get("action") == "done":
                return {"status": "done", "messages": self.messages, "rounds": round_num}

            guard = check(action)
            if guard["blocked"]:
                self.messages.append({
                    "role": "system",
                    "content": f"工具调用被拦截: {guard['reason']}",
                })
                continue

            tool_fn = TOOL_MAP.get(action.get("action"))
            if not tool_fn:
                self.messages.append({
                    "role": "system",
                    "content": f"未知工具: {action.get('action')}",
                })
                continue

            args = {k: v for k, v in action.items() if k != "action"}
            result = tool_fn(**args)
            self.messages.append({
                "role": "system",
                "content": f"工具执行结果: {json.dumps(result)}",
            })

        return {"status": "stopped", "messages": self.messages, "rounds": MAX_ROUNDS}
```

- [ ] Step 4: 运行测试验证通过
```
python -m pytest tests/test_agent.py -v
```

- [ ] Step 5: Commit
```
git add harness/agent.py tests/test_agent.py
git commit -m "feat: add agent main loop with 5-round limit"
```

---

### Task 6: Flask Web 界面

**Files:**
- Create: `app.py`
- Create: `templates/index.html`
- Create: `templates/settings.html`
- Create: `static/style.css`

- [ ] Step 1: 实现 `app.py`

```python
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
    action = {"type": "execute_shell", "command": data.get("command", "")}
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
```

- [ ] Step 2: 创建 `templates/index.html`

```html
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <title>Coding Agent</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="container">
        <h1>Coding Agent</h1>
        <div id="messages" class="messages"></div>
        <div class="input-area">
            <input type="text" id="user-input" placeholder="输入你的指令..." />
            <button onclick="sendMessage()">发送</button>
        </div>
    </div>
    <script>
        async function sendMessage() {
            const input = document.getElementById("user-input");
            const msg = input.value.trim();
            if (!msg) return;
            addMessage("user", msg);
            input.value = "";
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({message: msg}),
            });
            const data = await res.json();
            const last = data.messages[data.messages.length - 1];
            addMessage("assistant", last?.content || "完成");
            if (data.status === "stopped") {
                addMessage("system", "⚠️ 已到达 5 轮上限，任务暂停");
            }
        }
        function addMessage(role, content) {
            const div = document.getElementById("messages");
            const el = document.createElement("div");
            el.className = `message ${role}`;
            el.textContent = `[${role}] ${content}`;
            div.appendChild(el);
            div.scrollTop = div.scrollHeight;
        }
    </script>
</body>
</html>
```

- [ ] Step 3: 创建 `templates/settings.html`

```html
<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <title>设置 - Coding Agent</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="container">
        <h1>设置</h1>
        <div>
            <label>API Key 状态：</label>
            <span id="key-status">检查中...</span>
        </div>
        <form id="key-form" style="margin-top:20px">
            <input type="password" id="api-key" placeholder="输入 DeepSeek API Key" />
            <button type="submit">保存</button>
        </form>
        <button onclick="clearKey()" style="margin-top:10px;background:#d33">清除 Key</button>
        <p style="margin-top:20px"><a href="/">← 返回对话</a></p>
    </div>
    <script>
        async function checkStatus() {
            const res = await fetch("/api/key/status");
            const data = await res.json();
            document.getElementById("key-status").textContent =
                data.configured ? "✅ 已配置" : "❌ 未配置";
        }
        checkStatus();
        document.getElementById("key-form").onsubmit = async (e) => {
            e.preventDefault();
            const key = document.getElementById("api-key").value;
            await fetch("/api/key", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({api_key: key})});
            alert("已保存");
            checkStatus();
        };
        async function clearKey() {
            if (!confirm("确定清除 Key？")) return;
            await fetch("/api/key", {method: "DELETE"});
            alert("已清除");
            checkStatus();
        }
    </script>
</body>
</html>
```

- [ ] Step 4: 创建 `static/style.css`

```css
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, sans-serif; background: #f5f5f5; }
.container { max-width: 800px; margin: 0 auto; padding: 20px; }
h1 { margin-bottom: 20px; color: #333; }
.messages { background: #fff; border: 1px solid #ddd; border-radius: 8px; height: 400px; overflow-y: auto; padding: 10px; margin-bottom: 10px; }
.message { padding: 8px; margin: 4px 0; border-radius: 4px; white-space: pre-wrap; }
.message.user { background: #e3f2fd; }
.message.assistant { background: #f3e5f5; }
.message.system { background: #fff3e0; color: #e65100; }
.input-area { display: flex; gap: 8px; }
.input-area input { flex: 1; padding: 10px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px; }
.input-area button { padding: 10px 20px; background: #1976d2; color: #fff; border: none; border-radius: 4px; cursor: pointer; }
.input-area button:hover { background: #1565c0; }
a { color: #1976d2; }
button { padding: 8px 16px; border: none; border-radius: 4px; cursor: pointer; color: #fff; background: #1976d2; }
```

- [ ] Step 5: 运行验证
```
python app.py
```
浏览器打开 `http://localhost:5000`，确认页面能显示

- [ ] Step 6: Commit
```
git add app.py templates/ static/
git commit -m "feat: add Flask web UI with chat and settings pages"
```

---

### Task 7: 凭据加密存储

已在 Task 6 的 `app.py` 中内置，此 Task 验证加密逻辑独立可测。

**Files:**
- Modify: `app.py`
- Test: `tests/test_credentials.py`

- [ ] Step 1: 写测试 `tests/test_credentials.py`

```python
import os
import tempfile
import pytest
from app import save_key, load_key, clear_key


def test_save_and_load_key():
    key = "sk-test-key-12345"
    save_key(key)
    loaded = load_key()
    assert loaded == key
    clear_key()
    assert load_key() is None


def test_clear_key():
    save_key("test-key")
    clear_key()
    assert load_key() is None
```

- [ ] Step 2: 运行测试验证通过

- [ ] Step 3: Commit

---

### Task 8: 完整性测试

**Files:**
- Create: `tests/test_integration.py`

- [ ] Step 1: 写一个完整的 mock-LLM 机制演示测试

```python
import pytest
from harness.agent import Agent
from harness.llm_provider import MockProvider
from harness.guardrails import check


def test_guardrail_demo():
    """机制演示 ①：护栏拦截危险动作"""
    action = {"type": "execute_shell", "command": "rm -rf /"}
    result = check(action)
    assert result["blocked"] is True


def test_feedback_loop_demo():
    """机制演示 ②：反馈闭环 — 注入失败后 agent 改变行动"""
    mock = MockProvider()
    # 第1轮：尝试写一个文件（但路径非法）
    mock.set_response('{"action": "write_file", "path": "", "content": "test"}', 1)
    # 第2轮：收到失败反馈后，换正确路径
    mock.set_response('{"action": "write_file", "path": "/tmp/test_feedback.txt", "content": "hello"}', 2)
    # 第3轮：完成
    mock.set_response('{"action": "done", "summary": "done"}', 3)
    agent = Agent(llm=mock)
    result = agent.run("write a file")
    assert result["status"] == "done"


def test_max_rounds_demo():
    """机制演示 ③：5 轮停机"""
    mock = MockProvider()
    for i in range(1, 6):
        mock.set_response('{"action": "execute_shell", "command": "echo loop"}', i)
    agent = Agent(llm=mock)
    result = agent.run("keep going")
    assert result["status"] == "stopped"
    assert result["rounds"] == 5
```

- [ ] Step 2: 运行测试验证通过

- [ ] Step 3: Commit

---

### Task 9: Docker 分发

- [ ] Step 1: 创建 `Dockerfile`

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "app.py"]
```

- [ ] Step 2: 创建 `.dockerignore`

```
__pycache__/
*.pyc
.git/
tests/
.venv/
venv/
```

- [ ] Step 3: 本地构建并测试
```
docker build -t my-coding-agent .
docker run -p 5000:5000 my-coding-agent
```

- [ ] Step 4: Commit

---

### Task 10: CI 配置

- [ ] Step 1: 创建 `.gitlab-ci.yml`

```yaml
image: python:3.12-slim

before_script:
  - pip install --no-cache-dir -r requirements.txt

stages:
  - test

unit-test:
  stage: test
  script:
    - python -m pytest tests/ -v
  artifacts:
    reports:
      junit: report.xml
```

- [ ] Step 2: Commit

---

### Task 11: 项目文档收尾

- [ ] Step 1: 写 `README.md`

```markdown
# AI4SE Coding Agent Harness

一个轻量级 Coding Agent，通过 Web 页面用自然语言执行读写文件和 Shell 命令。

## 目录结构

- `app.py` — Flask Web 入口
- `harness/` — Agent 核心（主循环、LLM、护栏、工具）
- `tests/` — 单元测试
- `templates/` — Web 页面模板

## 快速开始

```bash
pip install -r requirements.txt
python app.py
```

浏览器打开 `http://localhost:5000`

## Docker

```bash
docker build -t my-coding-agent .
docker run -p 5000:5000 my-coding-agent
```

## API Key 配置

1. 打开 `http://localhost:5000/settings`
2. 输入 DeepSeek API Key（安全加密存储，不暴露明文）
3. 未配置 Key 时自动使用 Mock 模式

## 安全边界

- API Key 加密存储于 `~/.my-coding-agent/credentials.enc`
- 危险命令（rm -rf / 等）自动拦截
- Key 绝不写入日志或 Git 历史

## 测试

```bash
python -m pytest tests/ -v
```

## CI

配置在 `.gitlab-ci.yml`，包含 `unit-test` job。
```

- [ ] Step 2: 创建 `AGENT_LOG.md`

```markdown
# AGENT_LOG.md

| 时间 | Task | 技能 | 关键事件 | 人工干预 |
|------|------|------|----------|----------|
| Day 1 | SPEC | brainstorming | 完成设计文档 | - |
| Day 1 | PLAN | writing-plans | 完成实现计划 | - |
| ...  | ...  | ...      | ...      | ...    |
```

- [ ] Step 3: Commit

---

### Task 12: 过程文档与反思报告

- [ ] Step 1: 写 `SPEC_PROCESS.md`（记录 brainstorming 关键节点、至少 3 轮决策、冷启动验证记录）

- [ ] Step 2: 写 `REFLECTION.md`（1500-2500 字，回答作业要求的 7+ 个问题）

- [ ] Step 3: 最终复查 — 无真实凭据、CI pass、README 完整

- [ ] Step 4: Commit
