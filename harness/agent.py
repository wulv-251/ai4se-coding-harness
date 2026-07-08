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
