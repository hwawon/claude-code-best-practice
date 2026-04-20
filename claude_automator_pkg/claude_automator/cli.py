import sys

def main():
    if len(sys.argv) < 2:
        print("Usage: claude-automator [daemon|audit|dashboard]")
        sys.exit(1)
        
    command = sys.argv[1]
    
    if command == "daemon":
        from . import daemon
        daemon.run()
    elif command == "audit":
        from . import auditor
        auditor.run()
    elif command == "dashboard":
        from . import dashboard
        dashboard.run()
    else:
        print(f"Unknown command: {command}")
        print("Usage: claude-automator [daemon|audit|dashboard]")
        sys.exit(1)

if __name__ == "__main__":
    main()
