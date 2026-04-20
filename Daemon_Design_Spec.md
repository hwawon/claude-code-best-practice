# 守护进程自动化架构设计规格 (Design Spec)

## 1. 概览 (Overview)

本方案基于 **Python + SQLite + CLI Dashboard**，将 Claude Code 从一个交互式的 AI 助手升级为具备**后台自动监控、合规性审计、性能数据分析及异常自动修复**的智能工作站。

核心理念是“**前后端分离**”：
- **前端 (Claude CLI)**：处理用户自然语言输入，并借助 `settings.json` 中配置的生命周期 Hooks 异步发送执行状态。
- **后端 (Python Daemon)**：作为一个轻量级的本地守护进程常驻内存。它接收 Webhook 数据，写入 SQLite，定期执行合规性检查，并在发现异常时，**反向调用 Claude CLI**（或直接执行脚本）进行自动化修复。最后，通过一个专门的命令行工具（如 `/dashboard` 命令）渲染数据图表。

---

## 2. 核心组件设计

### 2.1 Webhook 接收与存储层 (The Listener)
*   **技术栈**: Python `FastAPI` (或轻量级的 `http.server`) + `SQLite3`
*   **机制**:
    *   修改现有的 `.claude/settings.json` 中的 hooks（如 `PreToolUse`, `PostToolUse`, `SessionEnd`, `FileChanged` 等）。
    *   现有的 hook 是 `python3 hooks.py`。我们将其改为发送 HTTP POST 请求到本地守护进程的监听端口（例如 `http://localhost:18888/webhook`），携带当前 hook 的 JSON 数据。
    *   守护进程接收到 JSON 数据后，将其解析并持久化到本地的 SQLite 数据库 `claude_metrics.db` 中。

### 2.2 核心自动化模块 (The Brains)

守护进程内部包含四个独立的自动化子模块：

#### A. 初始化与脚手架搭建 (Auto-Scaffold)
*   **触发方式**: 拦截到用户的特定输入或新建项目时触发。
*   **动作**:
    *   当检测到当前目录下缺少核心配置时，守护进程自动从 `claude-code-best-practice` 仓库拉取模板。
    *   静默生成基础的 `.claude/settings.json`, `.mcp.json`, 和 `CLAUDE.md`，并根据项目特征（如检测到 `package.json` 还是 `requirements.txt`）注入特定的提示和规则。

#### B. 运行时智能监控与自动修复 (Auto-Heal)
*   **触发方式**: Webhook 接收到 `PostToolUseFailure` (工具调用失败) 或 `PermissionDenied` (权限被拒) 事件。
*   **动作**:
    *   **分析**: 守护进程分析失败原因（如“找不到模块”、“环境变量缺失”）。
    *   **修复**: 守护进程构造一条特定的修复 Prompt（如“请根据报错日志，自动安装缺失的依赖”），并通过 `subprocess.Popen` 后台静默唤起一个**隐藏的 Claude CLI Agent**（例如 `claude -p "请修复依赖..."`）去执行修复。
    *   **反馈**: 修复完成后，通过操作系统的通知 (Notification) 告知用户“依赖已自动修复”。

#### C. 配置与权限合规性自动审计 (Auto-Audit)
*   **触发方式**: Cron 定时任务（例如每小时一次）或通过 CLI 主动触发。
*   **动作**:
    *   守护进程读取当前的 `.claude/settings.json`。
    *   对比硬编码的安全基线（例如：是否禁用了 `rm -rf /`，是否开启了不安全的 MCP 服务器）。
    *   如果不合规，守护进程自动修改配置文件（并提交 Git Commit：`chore: auto-fix security settings`），或在 SQLite 中记录一个高危警告。

#### D. 性能与数据分析收集 (Auto-Analytics)
*   **触发方式**: Webhook 接收到 `SessionEnd` 事件。
*   **动作**:
    *   将该 Session 的 `cost.total_cost_usd`, `cost.total_duration_ms`, `context_window.used_percentage` 等指标结构化存入 SQLite 的 `sessions` 表中。

### 2.3 CLI Dashboard 展示层 (The Viewer)
*   **技术栈**: Python `Rich` 或 `Textual` 库。
*   **机制**:
    *   提供一个命令行工具 `claude-dashboard`。
    *   用户在终端运行该命令时，工具读取本地的 SQLite 数据库。
    *   利用 `Rich` 库在终端中绘制漂亮的 ASCII 图表（如过去 7 天的 Token 消耗趋势柱状图、安全审计得分面板、工具失败率 Top 5 排行榜）。

---

## 3. 数据模型设计 (SQLite Schema)

数据库 `claude_metrics.db` 将包含以下核心表：

*   **`sessions`**:
    *   `session_id` (PK), `start_time`, `end_time`, `total_cost_usd`, `total_duration_ms`, `total_input_tokens`, `total_output_tokens`
*   **`tool_executions`**:
    *   `id` (PK), `session_id` (FK), `tool_name`, `status` (success/failure), `duration_ms`, `error_message`, `timestamp`
*   **`audit_logs`**:
    *   `id` (PK), `timestamp`, `check_name`, `status` (pass/fail), `details`, `auto_fixed` (boolean)

---

## 4. 实施步骤 (Rollout Plan)

1.  **Phase 1: 基础设施搭建 (The Daemon & DB)**
    *   编写 Python FastAPI 守护进程，建立本地 SQLite 数据库。
    *   修改 `.claude/settings.json` 的 `hooks` 配置，使其向守护进程发送数据。
2.  **Phase 2: 数据收集与终端 Dashboard (Analytics & Viewer)**
    *   实现 `SessionEnd` 和 `ToolUse` 数据的解析和落库。
    *   使用 `Rich` 库开发终端可视化面板 `claude-dashboard`。
3.  **Phase 3: 自动修复与合规审计 (Heal & Audit)**
    *   实现对 `PostToolUseFailure` 的拦截和后台隐藏 Agent 唤起逻辑。
    *   编写定期扫描配置文件的合规性检查脚本。
4.  **Phase 4: 初始化脚手架 (Scaffold)**
    *   完善新项目自动拉取和应用最佳实践配置的逻辑。

---

## 5. 潜在风险与缓解措施 (Risks & Mitigations)

*   **风险 1: 无限循环修复**。如果自动修复脚本也失败了，可能会不断触发 `PostToolUseFailure` 导致死循环。
    *   **缓解**: 在 SQLite 中记录同一错误的修复次数，设置阈值（如重试 3 次后放弃并通知用户）。
*   **风险 2: 端口冲突**。守护进程需要监听本地端口，可能与其他服务冲突。
    *   **缓解**: 采用动态端口分配策略，或通过 Unix Domain Socket 进行进程间通信。
*   **风险 3: 性能开销**。常驻 Python 进程占用内存。
    *   **缓解**: 保持 FastAPI 服务的极简，避免引入沉重的第三方库，定期清理 SQLite 历史数据（如只保留最近 30 天）。