
import requests
from bs4 import BeautifulSoup
from datetime import datetime

BASE_URL = "https://evenitto.com/gb/en/movies/king"

CITIES = [
    "london",
    "birmingham",
    "ruislip",
    "feltham",
    "edinburgh",
    "belfast",
]

DATE = "2026-12-25"


def main():
    expected_date = datetime.strptime(DATE, "%Y-%m-%d")
    expected_label = expected_date.strftime("%A %d %B").replace(" 0", " ")

    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0"
    })

    print("KING - DATE VERIFIED CINEWORLD LISTINGS")
    print("REQUESTED DATE:", expected_label)

    for city in CITIES:
        response = session.get(
            BASE_URL,
            params={"city": city, "day": DATE},
            timeout=30
        )

        print("\n" + "=" * 40)
        print("CITY:", city)
        print("STATUS:", response.status_code)

        if response.status_code != 200:
            print("SKIPPED: Page request failed")
            continue

        soup = BeautifulSoup(response.text, "html.parser")

        selected_day = soup.select_one(
            '[data-cy="event-dates-day"][aria-pressed="true"]'
        )

        if not selected_day:
            print("SKIPPED: Selected date not found")
            continue

        actual_label = selected_day.get("aria-label", "").strip()

        print("REQUESTED:", expected_label)
        print("RETURNED:", actual_label)

        if actual_label != expected_label:
            print("SKIPPED: DATE MISMATCH")
            continue

        venues = soup.select('[data-cy="event-dates-venue"]')
        cineworld_found = 0

        for venue in venues:
            venue_name = venue.get_text(" ", strip=True)

            if "cineworld" not in venue_name.lower():
                continue

            cineworld_found += 1

            print("\nCINEMA:", venue_name)

            slots = venue.select('[data-cy="event-dates-slot"]')

            for slot in slots:
                print("-", slot.get_text(" ", strip=True))

        if cineworld_found == 0:
            print("NO CINEWORLD LISTINGS FOR THIS DATE")

    print("\nDATE VERIFICATION COMPLETE")


if __name__ == "__main__":
    main()
