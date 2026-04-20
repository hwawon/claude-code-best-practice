# Claude Automator

Claude Automator is a background daemon and CLI toolset designed to supercharge your Claude Code CLI experience. It provides **Auto-Heal**, **Auto-Audit**, and a rich **Dashboard** to monitor and manage your AI agent's behavior.

## Installation

You can install this package locally using pip.

```bash
# Clone the repository (or extract the package)
cd claude_automator_pkg

# Install the package and its dependencies
pip install .
```

This will install the necessary dependencies (`fastapi`, `uvicorn`, `rich`) and make the `claude-automator` CLI command available globally.

## Usage

The tool provides three main commands:

### 1. Start the Daemon (Listener & Auto-Healer)
Run this command in the background to start listening for webhook events from Claude Code.
```bash
claude-automator daemon
```
*Note: Ensure your `.claude/settings.json` has the webhook hook configured to point to `http://127.0.0.1:18888/webhook`.*

### 2. Run Compliance Audit (Auto-Audit)
Run this to manually check your `.claude/settings.json` against security best practices.
```bash
claude-automator audit
```

### 3. View the Dashboard
Run this to see a visual summary of your session costs, tool failures, and audit logs.
```bash
claude-automator dashboard
```
