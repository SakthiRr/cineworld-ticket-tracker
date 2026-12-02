
from datetime import datetime, timezone

def main():
    now = datetime.now(timezone.utc)

    print("CINEWORLD TICKET TRACKER")
    print("Python execution successful!")
    print(f"Run time (UTC): {now.isoformat()}")
    print("Project: cineworld-ticket-tracker")

if __name__ == "__main__":
    main()
