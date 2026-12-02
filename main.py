from datetime import datetime, timezone
from cineworld import test_cineworld_api

def main():
    print("CINEWORLD AUTOMATIC TRACKER")
    print("Run time:", datetime.now(timezone.utc).isoformat())

    test_cineworld_api()

if __name__ == "__main__":
    main()