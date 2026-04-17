# Claude Code Best Practice - 项目 Wiki

## 1. 项目整体架构

本项目 (`claude-code-best-practice`) 是一个关于 Claude Code 工具的最佳实践、工作流模板及资源配置的集合库。它并非传统的纯软件工程项目，而是以 **配置即代码 (Configuration-as-Code)** 和 **提示即代码 (Prompt-as-Code)** 为核心理念的知识库与工作流集合。

整体架构分为两大部分：
- **核心能力层 (`.claude/` & `.codex/`)**：包含 Claude Code CLI 的直接配置，如 Agents (子代理)、Commands (指令)、Skills (技能) 以及 Hooks (生命周期钩子)，这些是实现自动化和自定义智能体工作流的基石。
- **知识与文档层**：包含了最佳实践 (`best-practice/`)、开发工作流 (`development-workflows/`)、提示与技巧 (`tips/`)、报告 (`reports/`) 等，记录了从“意念编程 (vibe coding)”到“智能体工程 (agentic engineering)”的演进过程及实现指导。

---

## 2. 主要模块职责

项目包含多个结构化的目录，分别承担不同的职责：

- **`.claude/`**: Claude Code 的核心配置目录，决定了 Claude CLI 在该目录下的行为。
  - **`agents/`**: 存放独立上下文的子代理 (Subagents)，用于执行专注的特定任务，如 `weather-agent.md`, `time-agent.md`。
  - **`commands/`**: 存放用户可调用的快捷指令 (Commands)，如 `/weather-orchestrator`，用于将特定的 Prompt 模板或工作流注入当前上下文。
  - **`skills/`**: 存放自定义技能 (Skills)，供 Claude 在需要时自动发现并调用，如 `weather-fetcher`, `presentation` 等工具。
  - **`hooks/`**: 存放 Claude 生命周期钩子的脚本及音频文件，用于在特定事件发生时触发动作（如通过脚本播放提示音）。
  - **`rules/` & `settings.json`**: 存放上下文规则以及全局或项目级别的细粒度配置。
- **`.codex/`**: 针对 Codex CLI 的类似配置，主要是钩子脚本 (`hooks.py`) 和配置文件。
- **`best-practice/`**: 存放各项特性的最佳实践说明文档，例如 Subagents、Skills、MCP 协议、Memory 的正确使用方式和配置范例。
- **`development-workflows/`**: 存放进阶的开发工作流设计，如跨模型协同工作流 (Cross-Model Workflow) 和 RPI (Research-Plan-Implement) 工作流机制。
- **`orchestration-workflow/`**: 存放 `Command -> Agent -> Skill` 的复杂编排工作流示例及实现细节。
- **`tips/` & `reports/`**: 存放从 Claude Code 核心团队 (如 Boris Cherny) 处收集的每日技巧总结和深度分析报告。

---

## 3. 关键类与函数说明

尽管项目主要由 Markdown 文件和 JSON 配置组成，但在 `.claude/hooks/scripts/hooks.py` (及 `.codex/hooks/scripts/hooks.py`) 中包含了核心的 Python 逻辑，用于处理 Claude Code 的生命周期钩子并播放音效反馈：

### **脚本: `hooks.py`**
- **职责**: 拦截 Claude Code 发出的事件（如 `PreToolUse`, `PostToolUse` 等），根据配置文件和事件类型，通过操作系统的音频播放器发出声音反馈。
- **关键函数**:
  - **`get_audio_player()`**: 探测当前操作系统的音频播放器。macOS 默认使用 `afplay`，Linux 会依次尝试 `paplay`/`aplay`/`ffplay`，Windows 则返回特殊标记并使用 Python 内置 `winsound` 模块。
  - **`play_sound(sound_name)`**: 接收需要播放的音频文件名，构建音频文件路径并调用对应的音频播放器进行播放。
  - **`is_hook_disabled(event_name)`**: 读取配置目录下的 `hooks-config.local.json` 或 `hooks-config.json`，检查某个钩子是否被用户禁用。
  - **`log_hook_data(hook_data, agent_name)`**: 记录事件日志，支持主会话与子代理 (sub-agent) 的来源区分，将结构化数据输出到 `hooks-log.jsonl` 中。
  - **`detect_bash_command_sound(command)`**: 使用正则表达式解析工具调用的 bash 命令（例如 `git commit`），以便为其播放特定的声音（如 `pretooluse-git-committing`）。
  - **`get_sound_name(hook_data, agent_name)`**: 综合事件名、工具名称和上下文信息，返回正确的音效文件名称，并支持 Subagent 特有音效的映射 (`AGENT_HOOK_SOUND_MAP`)。

---

## 4. 依赖关系

- **运行环境**:
  - `Claude Code CLI`: 运行智能体、命令和技能的核心平台引擎。
  - `Python 3.x`: 用于运行生命周期钩子脚本 `hooks.py`。
- **系统依赖 (用于 Hooks 音效反馈)**:
  - macOS: 自带 `afplay` 工具。
  - Linux: 需要安装 PulseAudio (`paplay`)、ALSA (`aplay`) 或 `mpg123`/`ffplay` 等音频播放组件。
  - Windows: 依赖 Python 标准库内置的 `winsound` 模块，无需额外安装。
- **配置与工具依赖**:
  - `.mcp.json` 和 `settings.json` 中可能定义了 Model Context Protocol (MCP) 服务器的依赖和配置连接。

---

## 5. 项目运行方式

本项目不是传统意义上需要构建 (Build) 或编译的软件项目，其核心是一套可直接在 Claude Code 环境下运行的“配置与指令库”。运行步骤如下：

1. **环境准备**:
   - 确保全局安装了最新版本的 Claude Code CLI：
     ```bash
     npm install -g @anthropic-ai/claude-code
     ```
   - 确保系统中安装了 Python 3（用于支持生命周期钩子和音效）。

2. **获取与进入项目**:
   ```bash
   git clone https://github.com/shanraisshan/claude-code-best-practice.git
   cd claude-code-best-practice
   ```

3. **启动交互环境**:
   在项目根目录下直接运行以下命令以启动 Claude 交互终端：
   ```bash
   claude
   ```

4. **体验编排工作流与工具**:
   在 Claude 交互界面中，直接输入预设的快捷指令（如体验项目自带的编排示例）：
   ```text
   /weather-orchestrator
   ```
   - **执行过程**: 该指令将触发 `.claude/commands/weather-orchestrator.md`，随后 Claude 会根据上下文自动调用相应的子代理 (Agents) 和技能 (Skills) 获取天气数据并生成图表。
   - **音效反馈**: 期间由于 `hooks.py` 的介入，会在工具调用前 (`PreToolUse`)、调用后 (`PostToolUse`)、权限请求 (`PermissionRequest`) 等关键生命周期节点播放定制提示音。
