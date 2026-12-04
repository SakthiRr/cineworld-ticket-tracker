
import json
import time
from collections import Counter
from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"
SHOWTIME_ID = "044-276713"


def get_token(session):
    home = session.get(HOME_URL, timeout=30)

    print("Homepage HTTP status:", home.status_code)

    if home.status_code not in (200, 404):
        print("Homepage request failed.")
        return None

    soup = BeautifulSoup(home.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        print("Page data not found.")
        return None

    try:
        data = json.loads(script.string or script.get_text())
        return data["props"]["pageProps"]["environment"]["gasToken"]
    except (ValueError, KeyError, TypeError):
        print("Guest token unavailable.")
        return None


def request_preview(session, headers, request_number):
    print("\n" + "=" * 45)
    print(f"PREVIEW REQUEST {request_number}")
    print("=" * 45)

    try:
        response = session.get(
            API_BASE + f"showtimes/{SHOWTIME_ID}/seat-availability",
            params={"preview": "true"},
            headers=headers,
            timeout=30
        )
    except Exception as error:
        print("Request error:", type(error).__name__)
        return

    print("HTTP status:", response.status_code)

    for key, value in response.headers.items():
        if any(word in key.lower() for word in [
            "cache", "age", "etag", "rate", "retry"
        ]):
            print(key, ":", value)

    if response.status_code != 200:
        print("Response:", response.text[:1000])
        return

    try:
        result = response.json()
    except ValueError:
        print("Invalid JSON response.")
        return

    seats = result.get("seatAvailabilities", [])

    if not isinstance(seats, list) or not seats:
        print("No individual seat records returned.")
        return

    counts = Counter(
        seat.get("status", "Unknown")
        for seat in seats
    )

    print("Total seats:", len(seats))
    print("Available:", counts.get("Available", 0))
    print("Sold:", counts.get("Sold", 0))
    print("Broken:", counts.get("Broken", 0))
    print("House:", counts.get("House", 0))


def main():
    session = requests.Session(impersonate="chrome")

    print("CINEWORLD REPEATED PREVIEW CACHE TEST")
    print("SHOWTIME:", SHOWTIME_ID)

    token = get_token(session)

    if not token:
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/",
    }

    request_preview(session, headers, 1)

    print("\nWaiting 5 seconds...")
    time.sleep(5)

    request_preview(session, headers, 2)

    print("\nTEST COMPLETE")


if __name__ == "__main__":
    main()
