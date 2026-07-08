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
