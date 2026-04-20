import os
import json
import sqlite3
from datetime import datetime

DB_PATH = "/workspace/claude_metrics.db"
SETTINGS_PATH = "/workspace/.claude/settings.json"

def run_audit():
    print("[Auto-Audit] Starting configuration audit...")
    if not os.path.exists(SETTINGS_PATH):
        record_audit("Settings Existence", "fail", f"Missing {SETTINGS_PATH}")
        return

    with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
        try:
            settings = json.load(f)
        except json.JSONDecodeError as e:
            record_audit("Settings Valid JSON", "fail", f"Invalid JSON: {e}")
            return

    # Check 1: Ensure high-risk bash commands are in 'ask' list, not 'allow'
    permissions = settings.get("permissions", {})
    allow_list = permissions.get("allow", [])
    ask_list = permissions.get("ask", [])
    
    high_risk_commands = ["Bash(rm *)", "Bash(chmod *)", "Bash(npm *)", "Bash(kill *)"]
    missing_from_ask = []
    found_in_allow = []

    for cmd in high_risk_commands:
        if cmd not in ask_list:
            missing_from_ask.append(cmd)
        if cmd in allow_list:
            found_in_allow.append(cmd)

    if found_in_allow:
        record_audit("Security: High Risk Bash Commands", "fail", f"High risk commands found in 'allow' list: {found_in_allow}")
    elif missing_from_ask:
        record_audit("Security: High Risk Bash Commands", "fail", f"High risk commands missing from 'ask' list: {missing_from_ask}")
    else:
        record_audit("Security: High Risk Bash Commands", "pass", "All critical bash commands are properly gated.")

    # Check 2: Ensure hooks point to local script and not external URLs directly (except webhook)
    hooks = settings.get("hooks", {})
    insecure_hooks = []
    for hook_name, hook_configs in hooks.items():
        for hook_conf in hook_configs:
            for item in hook_conf.get("hooks", []):
                # Check for potentially insecure direct command execution (e.g. curl/wget)
                if item.get("type") == "command" and ("curl " in item.get("command", "") or "wget " in item.get("command", "")):
                     insecure_hooks.append(f"{hook_name}: {item.get('command')}")
                     
    if insecure_hooks:
        record_audit("Security: Safe Hooks", "fail", f"Found potentially insecure hook commands: {insecure_hooks}")
    else:
        record_audit("Security: Safe Hooks", "pass", "No obviously insecure hook commands detected.")

    print("[Auto-Audit] Audit completed.")

def record_audit(check_name, status, details):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO audit_logs (timestamp, check_name, status, details, auto_fixed)
        VALUES (?, ?, ?, ?, ?)
    ''', (datetime.now().isoformat(), check_name, status, details, False))
    conn.commit()
    conn.close()
    print(f"[Auto-Audit] Recorded: {check_name} -> {status.upper()}")

if __name__ == "__main__":
    run_audit()
