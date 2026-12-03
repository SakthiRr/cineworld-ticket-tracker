import requests
from bs4 import BeautifulSoup

BASE_URL = "https://evenitto.com/gb/en/movies/king"

TESTS = [
    ("original", {"city": "london"}),
    ("date", {"city": "london", "date": "2026-12-25"}),
    ("day", {"city": "london", "day": "2026-12-25"}),
    ("from", {"city": "london", "from": "2026-12-25"}),
]


def main():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0"
    })

    for test_name, params in TESTS:
        response = session.get(
            BASE_URL,
            params=params,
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

        print("\nTEST:", test_name)
        print("URL:", response.url)
        print("STATUS:", response.status_code)
        print(
            "SELECTED DATE:",
            selected_day.get("aria-label") if selected_day else "Not found"
        )
        print(
            "SELECTED CITY:",
            selected_city.get_text(" ", strip=True) if selected_city else "Not found"
        )
        print("VENUES ON PAGE:", len(venues))
        print("SHOWTIMES ON PAGE:", len(slots))


if __name__ == "__main__":
    main()