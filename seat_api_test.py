
import json
from collections import Counter
from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_URL = (
    "https://digital-api.cineworld.co.uk/ocapi/v1/"
    "showtimes/118-70727/seat-availability"
)

def main():
    session = requests.Session(impersonate="chrome")

    print("CINEWORLD SEAT DATA INSPECTION")
    print("=" * 45)

    home = session.get(HOME_URL, timeout=30)
    print("Homepage status:", home.status_code)

    if home.status_code not in (200, 404):
        print("STOP: Homepage request failed.")
        return

    soup = BeautifulSoup(home.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        print("STOP: Page data not found.")
        return

    try:
        data = json.loads(script.string or script.get_text())
        token = data["props"]["pageProps"]["environment"]["gasToken"]
    except (ValueError, KeyError, TypeError):
        print("STOP: Guest token unavailable.")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/",
    }

    response = session.get(API_URL, headers=headers, timeout=30)

    print("Seat API status:", response.status_code)

    if response.status_code != 200:
        print("STOP: Seat API request failed.")
        return

    result = response.json()
    seats = result.get("seatAvailabilities", [])

    print("\nSEAT COUNTS")
    print("-" * 30)
    print("Total detected:", len(seats))
    print("\nFIRST 3 SEAT RECORDS")
    print(json.dumps(seats[:3], indent=2))

    counts = Counter(
        str(seat.get("status", "Unknown"))
        for seat in seats
    )

    for status in ["Available", "Sold", "Broken", "House"]:
        print(f"{status}: {counts.get(status, 0)}")

    unknown = {
        key: value for key, value in counts.items()
        if key not in ["Available", "Sold", "Broken", "House"]
    }

    if unknown:
        print("Other statuses:", dict(unknown))

    print("\nSOLD OUT:", result.get("isSoldOut"))

    print("\nSUMMARY")
    print(json.dumps(result.get("summary"), indent=2))

    print("\nAREA CATEGORY SUMMARIES")
    print(json.dumps(
        result.get("areaCategorySummaries"),
        indent=2
    ))

    print("\nRESULT: SEAT DATA INSPECTION COMPLETE")

if __name__ == "__main__":
    main()
