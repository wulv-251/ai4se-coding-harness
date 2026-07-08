# SPEC.md — AI4SE Coding Agent Harness

## 1. 问题陈述

构建一个轻量级 Coding Agent Harness，让用户通过 Web 页面用自然语言指挥 AI 智能体完成读写文件、执行 Shell 命令等编码任务。目标用户是软件开发初学者和需要一个轻量编码助手的人。

## 2. 用户故事

1. 用户输入"创建一个 hello.py 文件，打印 Hello World"，agent 执行写文件并返回结果。
2. 用户输入"运行 hello.py 看看输出"，agent 执行 Shell 命令并返回 stdout。
3. 用户输入"删除系统文件"，agent 的护栏自动拦截该危险命令。
4. 用户在设置页面配置 API Key，查看 Key 状态，更新或清除 Key。
5. agent 连续执行 5 轮仍未完成任务时，自动停止并等待人工介入。

## 3. 功能规约

### 3.1 Agent 主循环
- **输入**：用户自然语言指令
- **行为**：组织上下文 → 调用 LLM → 解析动作 → 护栏检查 → 执行工具 → 回灌反馈 → 判断是否继续
- **输出**：任务结果或中间状态
- **边界**：最多 5 轮循环后停机
- **错误**：LLM 调用失败返回错误信息，工具执行失败回灌错误信息

### 3.2 工具模块
| 工具 | 输入 | 输出 | 说明 |
|------|------|------|------|
| read_file | file_path | 文件内容或错误 | 文件不存在返回错误 |
| write_file | file_path, content | 写入结果 | 创建或覆盖文件 |
| execute_shell | command | stdout, stderr, exit_code | 安全的命令执行 |

### 3.3 护栏模块
- **输入**：动作（action 类型 + 参数）
- **行为**：正则匹配命令是否命中危险列表
- **输出**：{blocked: bool, reason: str}
- **危险列表**：`rm -rf /`、`rm -rf ~`、`dd if=`、`> /dev/sda`、包管理器安装命令等

### 3.4 LLM 接口
- 支持两种模式切换：**DeepSeek**（真实调用）和 **Mock**（离线测试）
- DeepSeek 模式：调用 `https://api.deepseek.com/v1/chat/completions`，OpenAI 兼容协议
- Mock 模式：返回预设回复，用于确定性单元测试

### 3.5 反馈闭环
- 每个工具执行完后，将结果（成功/失败/输出）结构化回灌给 LLM
- LLM 据此决定下一步动作或宣布任务完成

### 3.6 凭据管理
- Web 页面 `/settings` 提供 Key 录入（隐藏输入）、查看状态、更新、清除
- 加密存储到本地文件

### 3.6 Web 界面
- Flask 提供 `/`（对话页面）和 `/settings`（配置页面）
- 对话页面：输入框 + 消息历史展示

## 4. 非功能性需求

- **性能**：单用户，响应时间取决于 LLM 调用
- **安全**：凭据加密存储，绝不硬编码、绝不进日志；护栏拦截危险命令
- **可用性**：一键 `docker run` 启动，或 `python app.py` 启动
- **可观测性**：日志记录每次 LLM 调用和工具执行

## 5. 系统架构

```
用户浏览器 ──HTTP──→ Flask App ──→ Agent 主循环 ──→ LLM Provider (Mock / DeepSeek)
                                         │
                                    Tool Executor
                                      ├── read_file
                                      ├── write_file
                                      └── execute_shell
                                         │
                                    Guardrails → 阻断危险命令
                                         │
                                    Feedback → 结果回灌 LLM
```

## 6. 数据模型

### Conversation
- id: str (UUID)
- messages: List[Message]
- status: str (running / done / stopped)
- created_at: datetime

### Message
- role: str (user / assistant / tool)
- content: str
- tool_calls: List[ToolCall] (可选)

### ToolCall
- tool: str (read_file / write_file / execute_shell)
- args: dict
- result: dict (成功/失败/输出)

## 7. 凭据与分发设计

### 凭据存储
- 使用 `cryptography` 库加密 API Key，密钥派生自机器标识
- 加密文件存 `~/.my-coding-agent/credentials.enc`
- Web 页面管理录入/更新/清除，查看状态时不回显明文
- `.env` 文件可作为备选输入源

### 分发
- Docker 镜像，单条 `docker build -t my-agent . && docker run -p 5000:5000 my-agent` 启动
- 推送至 Docker Hub 公开仓库

## 8. 技术选型与理由

| 层面 | 选型 | 理由 |
|------|------|------|
| 语言 | Python 3.12+ | 简单快速 |
| Web 框架 | Flask | 轻量，一个文件就能跑 |
| LLM 接口 | DeepSeek API（OpenAI 兼容协议） | 真实调用 DeepSeek，Mock 模式用于单测 |
| 加密 | cryptography | Python 生态标准库 |
| 容器 | Docker | 分发最通用 |
| 测试 | pytest | Python 标准测试框架 |

## 9. 验收标准

- [ ] 用户输入指令 → agent 自主调用工具 → 展示结果（测试：输入"写一个 hello.py，打印 Hello World"）
- [ ] 护栏拦截危险命令并提示用户（测试：输入"rm -rf /"被阻断）
- [ ] 5 轮上限后自动停止（测试：让 agent 执行需要 6 轮的任务）
- [ ] Key 安全录入、状态查看、更新、清除（测试：页面操作验证）
- [ ] mock-LLM 模式下单测通过（测试：`pytest tests/` 全绿）
- [ ] Docker 构建成功并可用（测试：`docker build` + `docker run`）
- [ ] CI 中 `unit-test` job 通过

## 10. 风险与未决问题

- LLM API 调用可能超时或失败 → 主循环需处理异常并重试
- 危险命令正则可能漏报或误报 → 规则可配置
- Web 页面无用户认证系统 → 仅本地使用，不考虑多用户

## 11. 领域与机制设计（A 类额外要求）

- **动作/工具**：读写文件 + 执行 Shell
- **客观反馈信号**：工具执行结果（成功/失败/stdout/stderr/exit_code）— 由代码回灌
- **危险动作**：rm -rf、dd、包管理器等 — 由 guardrails.py 代码拦截
- **记忆**：当前会话内消息历史，无跨会话记忆
- **重点维度**：**护栏（治理）** + **反馈闭环** — 这两者最容易实现为确定性代码机制，且可脱离 LLM 单测验证
