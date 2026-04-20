import sqlite3
import json
from datetime import datetime
from fastapi import FastAPI, Request, BackgroundTasks
import uvicorn
import subprocess

app = FastAPI(title="Claude Automator Daemon")
DB_PATH = "claude_metrics.db"

def init_db():
    """初始化 SQLite 数据库和表结构"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 记录 Session 信息
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            start_time TEXT,
            end_time TEXT,
            total_cost_usd REAL,
            total_duration_ms INTEGER,
            total_input_tokens INTEGER,
            total_output_tokens INTEGER
        )
    ''')
    
    # 记录工具执行情况
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tool_executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            tool_name TEXT,
            status TEXT,
            duration_ms INTEGER,
            error_message TEXT,
            timestamp TEXT
        )
    ''')
    
    # 记录审计日志
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            check_name TEXT,
            status TEXT,
            details TEXT,
            auto_fixed BOOLEAN
        )
    ''')
    
    conn.commit()
    conn.close()

def handle_post_tool_use_failure(data: dict):
    """处理工具调用失败，触发自动修复逻辑"""
    tool_name = data.get("tool_name", "unknown")
    error_msg = data.get("error", "unknown error")
    print(f"[Auto-Heal] Detected failure in tool: {tool_name}. Error: {error_msg}")
    
    # 构建专门用于修复的 prompt
    repair_prompt = f"""
    The tool '{tool_name}' just failed with the following error:
    {error_msg}
    
    Please analyze this error and automatically fix the underlying issue if possible.
    If it's a missing dependency, install it. If it's a syntax error, patch the file.
    Return a brief summary of what you fixed.
    """
    
    print(f"[Auto-Heal] Launching hidden agent to attempt repair...")
    try:
        # 使用 subprocess 唤起一个新的 claude agent 进程，以非交互模式 (-p) 运行修复 prompt
        # 这里使用 subprocess.run 并在后台执行（在真实的守护进程中可以使用 Popen 避免阻塞）
        result = subprocess.run(
            ["claude", "-p", repair_prompt],
            capture_output=True,
            text=True,
            timeout=120  # 限制修复时间最多 2 分钟
        )
        print(f"[Auto-Heal] Repair attempt finished. Return code: {result.returncode}")
        print(f"[Auto-Heal] Repair output: {result.stdout.strip()}")
        
        # 记录修复尝试的结果到日志 (可选，此处仅打印)
    except subprocess.TimeoutExpired:
        print(f"[Auto-Heal] Repair agent timed out after 120s.")
    except Exception as e:
        print(f"[Auto-Heal] Failed to launch repair agent: {e}")

def handle_session_end(data: dict):
    """处理 Session 结束，记录性能数据"""
    session_id = data.get("session_id", "unknown")
    cost = data.get("cost", {})
    context = data.get("context_window", {})
    
    print(f"[Auto-Analytics] Recording session data for {session_id}")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO sessions 
        (session_id, end_time, total_cost_usd, total_duration_ms, total_input_tokens, total_output_tokens)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        session_id,
        datetime.now().isoformat(),
        cost.get("total_cost_usd", 0.0),
        cost.get("total_duration_ms", 0),
        context.get("total_input_tokens", 0),
        context.get("total_output_tokens", 0)
    ))
    conn.commit()
    conn.close()

@app.on_event("startup")
def startup_event():
    print("Starting Claude Automator Daemon...")
    init_db()

@app.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    """接收来自 Claude Code 的 Webhook 事件"""
    try:
        data = await request.json()
        event_name = data.get("hook_event_name")
        
        print(f"Received webhook event: {event_name}")
        
        if event_name == "PostToolUseFailure":
            background_tasks.add_task(handle_post_tool_use_failure, data)
        elif event_name == "SessionEnd":
            background_tasks.add_task(handle_session_end, data)
            
        # 统一将工具调用日志记录到数据库 (这里以简化形式演示)
        if event_name in ["PostToolUse", "PostToolUseFailure"]:
             conn = sqlite3.connect(DB_PATH)
             cursor = conn.cursor()
             cursor.execute('''
                 INSERT INTO tool_executions (session_id, tool_name, status, error_message, timestamp)
                 VALUES (?, ?, ?, ?, ?)
             ''', (
                 data.get("session_id", "unknown"),
                 data.get("tool_name", "unknown"),
                 "failure" if event_name == "PostToolUseFailure" else "success",
                 data.get("error", ""),
                 datetime.now().isoformat()
             ))
             conn.commit()
             conn.close()

        return {"status": "success", "event": event_name}
    except Exception as e:
        print(f"Error processing webhook: {e}")
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=18888)
