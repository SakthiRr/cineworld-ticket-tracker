
import requests
from bs4 import BeautifulSoup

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
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0"
    })

    for city in CITIES:
        response = session.get(
            BASE_URL,
            params={
                "city": city,
                "day": DATE
            },
            timeout=30
        )

        soup = BeautifulSoup(response.text, "html.parser")

        selected_day = soup.select_one(
            '[data-cy="event-dates-day"][aria-pressed="true"]'
        )

        selected_city = soup.select_one(
            '[data-cy="event-dates-place"][aria-pressed="true"]'
        )

        venues = soup.select('[data-cy="event-dates-venue"]')
        slots = soup.select('[data-cy="event-dates-slot"]')

        cineworld_count = sum(
            "cineworld" in venue.get_text(" ", strip=True).lower()
            for venue in venues
        )

        print("\nCITY:", city)
        print("STATUS:", response.status_code)
        print(
            "SELECTED CITY:",
            selected_city.get_text(" ", strip=True)
            if selected_city else "Not found"
        )
        print(
            "SELECTED DATE:",
            selected_day.get("aria-label")
            if selected_day else "Not found"
        )
        print("VENUES:", len(venues))
        print("CINEWORLD VENUES:", cineworld_count)
        print("SHOWTIMES:", len(slots))


if __name__ == "__main__":
    main()
