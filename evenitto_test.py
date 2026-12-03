import requests
from bs4 import BeautifulSoup

URL = "https://evenitto.com/gb/en/movies/king?city=london"


def main():
    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("STATUS:", response.status_code)

    soup = BeautifulSoup(response.text, "html.parser")

    print("\n--- DATE BUTTONS ---")

    for button in soup.select('[data-cy="event-dates-day"]'):
        print({
            "text": button.get_text(" ", strip=True),
            "aria_label": button.get("aria-label"),
            "aria_pressed": button.get("aria-pressed"),
            "attributes": button.attrs
        })

    print("\n--- CITY BUTTONS ---")

    for button in soup.select(
        '[data-cy*="event-dates-place"], '
        '[data-cy*="event-dates-city"], '
        '.eps-chip'
    ):
        print({
            "text": button.get_text(" ", strip=True),
            "attributes": button.attrs
        })


if __name__ == "__main__":
    main()