import sqlite3
import os
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich import box

DB_PATH = "claude_metrics.db"
console = Console()

def ensure_db():
    if not os.path.exists(DB_PATH):
        console.print(f"[bold red]Error: Database file {os.path.abspath(DB_PATH)} not found.[/bold red]")
        console.print("Please run `claude-automator daemon` first and wait for data collection.")
        return False
    return True

def get_tool_failures():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT tool_name, error_message, timestamp 
            FROM tool_executions 
            WHERE status = 'failure' 
            ORDER BY timestamp DESC 
            LIMIT 5
        ''')
        rows = cursor.fetchall()
        conn.close()
        return rows
    except sqlite3.OperationalError:
        return []

def get_session_stats():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT COUNT(*), SUM(total_cost_usd), SUM(total_input_tokens + total_output_tokens) 
            FROM sessions
        ''')
        row = cursor.fetchone()
        conn.close()
        return row
    except sqlite3.OperationalError:
        return (0, 0.0, 0)

def get_audit_logs():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT timestamp, check_name, status, details 
            FROM audit_logs 
            ORDER BY timestamp DESC 
            LIMIT 5
        ''')
        rows = cursor.fetchall()
        conn.close()
        return rows
    except sqlite3.OperationalError:
        return []

def draw_dashboard():
    if not ensure_db():
        return
        
    console.clear()
    console.print(Panel(f"[bold cyan]Claude Automator Dashboard[/bold cyan]\nDatabase: {os.path.abspath(DB_PATH)}", box=box.DOUBLE, expand=False))
    
    # Session Stats
    stats = get_session_stats()
    total_sessions = stats[0] if stats[0] else 0
    total_cost = stats[1] if stats[1] else 0.0
    total_tokens = stats[2] if stats[2] else 0
    
    stats_table = Table(show_header=True, header_style="bold magenta", box=box.SIMPLE)
    stats_table.add_column("Total Sessions", justify="center")
    stats_table.add_column("Total Cost (USD)", justify="center")
    stats_table.add_column("Total Tokens Used", justify="center")
    stats_table.add_row(str(total_sessions), f"${total_cost:.4f}", str(total_tokens))
    
    console.print("\n[bold]Session Overview[/bold]")
    console.print(stats_table)
    
    # Tool Failures
    failures = get_tool_failures()
    failures_table = Table(show_header=True, header_style="bold red", box=box.SIMPLE)
    failures_table.add_column("Timestamp", style="dim", width=20)
    failures_table.add_column("Tool", justify="right", style="cyan")
    failures_table.add_column("Error Message", style="red")
    
    if not failures:
        failures_table.add_row("-", "-", "No tool failures recorded.")
    else:
        for row in failures:
            failures_table.add_row(row[2], row[0], row[1])
            
    console.print("\n[bold]Recent Tool Failures (Auto-Heal Triggers)[/bold]")
    console.print(failures_table)
    
    # Audit Logs
    audit_logs = get_audit_logs()
    audit_table = Table(show_header=True, header_style="bold yellow", box=box.SIMPLE)
    audit_table.add_column("Timestamp", style="dim", width=20)
    audit_table.add_column("Check Name", justify="left", style="cyan")
    audit_table.add_column("Status", justify="center")
    audit_table.add_column("Details", style="yellow")
    
    if not audit_logs:
        audit_table.add_row("-", "-", "-", "No audit logs recorded.")
    else:
        for row in audit_logs:
            status_style = "[green]PASS[/green]" if row[2] == "pass" else "[red]FAIL[/red]"
            audit_table.add_row(row[0], row[1], status_style, row[3])
            
    console.print("\n[bold]Compliance Audit Logs[/bold]")
    console.print(audit_table)
    console.print("\n")

def run():
    draw_dashboard()

if __name__ == "__main__":
    run()
