from datetime import datetime, timezone
from cineworld import test_cineworld_connection

def main():
    print("CINEWORLD AUTOMATIC TRACKER")
    print("Run time:", datetime.now(timezone.utc).isoformat())

    test_cineworld_connection()

if __name__ == "__main__":
    main()
