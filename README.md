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
