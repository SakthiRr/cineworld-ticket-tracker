
import json
from collections import Counter
from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"
SHOWTIME_ID = "044-276713"


def main():
    session = requests.Session(impersonate="chrome")

    print("=" * 50)
    print("CINEWORLD PREVIEW SEAT TEST")
    print("SHOWTIME:", SHOWTIME_ID)
    print("=" * 50)

    # Get homepage and guest token
    home = session.get(HOME_URL, timeout=30)

    print("Homepage HTTP status:", home.status_code)

    if home.status_code not in (200, 404):
        print("Homepage request failed.")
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

    print("Guest token obtained. Value hidden.")

    headers = {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/",
    }

    # Request preview seat availability
    print("\nRequesting preview seat availability...")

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

    # Inspect cache and rate-limit response headers
    print("\nCACHE AND RATE-LIMIT HEADERS")
    print("-" * 40)

    found_header = False

    for key, value in response.headers.items():
        if any(word in key.lower() for word in [
            "cache", "age", "etag", "rate", "retry", "vary"
        ]):
            print(key, ":", value)
            found_header = True

    if not found_header:
        print("No matching cache or rate-limit headers found.")

    if response.status_code == 429:
        print("\nCLOUDFLARE RATE LIMIT DETECTED")
        print("Response body:", response.text[:1000])
        return

    if response.status_code != 200:
        print("\nRequest unsuccessful.")
        print("Response:", response.text[:1000])
        return

    # Read individual seat records
    try:
        result = response.json()
    except ValueError:
        print("Response was not valid JSON.")
        return

    seats = result.get("seatAvailabilities", [])

    if not isinstance(seats, list) or not seats:
        print("No individual seat records returned.")
        return

    counts = Counter(
        seat.get("status", "Unknown")
        for seat in seats
    )

    print("\nSEAT AVAILABILITY RESULTS")
    print("-" * 40)
    print("Total seats:", len(seats))
    print("Available:", counts.get("Available", 0))
    print("Sold:", counts.get("Sold", 0))
    print("Broken:", counts.get("Broken", 0))
    print("House:", counts.get("House", 0))

    print("\nRESULT: PREVIEW REQUEST SUCCEEDED")
    print("=" * 50)


if __name__ == "__main__":
    main()
