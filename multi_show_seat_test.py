
import json
from collections import Counter
from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"
SHOWTIME_ID = "044-276713"


def main():
    session = requests.Session(impersonate="chrome")

    print("CINEWORLD PREVIEW SEAT TEST")
    print("SHOWTIME:", SHOWTIME_ID)

    home = session.get(HOME_URL, timeout=30)

    if home.status_code not in (200, 404):
        print("Homepage failed:", home.status_code)
        return

    soup = BeautifulSoup(home.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        print("Page data not found.")
        return

    try:
        data = json.loads(script.string or script.get_text())
        token = data["props"]["pageProps"]["environment"]["gasToken"]
    except (ValueError, KeyError, TypeError):
        print("Guest token unavailable.")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/",
    }

    print("Requesting preview seat availability...")

    response = session.get(
        API_BASE + f"showtimes/{SHOWTIME_ID}/seat-availability",
        params={"preview": "true"},
        headers=headers,
        timeout=30
    )

    print("HTTP status:", response.status_code)

    if response.status_code != 200:
        print("Request unsuccessful.")
        print("Response:", response.text[:1000])
        return

    result = response.json()
    seats = result.get("seatAvailabilities", [])

    if not seats:
        print("No individual seat records returned.")
        return

    counts = Counter(
        seat.get("status", "Unknown") for seat in seats
    )

    print("Total seats:", len(seats))
    print("Available:", counts.get("Available", 0))
    print("Sold:", counts.get("Sold", 0))
    print("Broken:", counts.get("Broken", 0))
    print("House:", counts.get("House", 0))
    print("RESULT: PREVIEW REQUEST SUCCEEDED")


if __name__ == "__main__":
    main()
