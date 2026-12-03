
import requests
from bs4 import BeautifulSoup


def main():
    URL = "https://evenitto.com/gb/en/movies/king?city=london"

    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("HTTP STATUS:", response.status_code)

    if response.status_code != 200:
        print("Could not load Evenitto.")
        return

    soup = BeautifulSoup(response.text, "html.parser")

    print("\n--- CITY SELECTORS ---")

    for element in soup.select('[data-cy="event-dates-place"]'):
        print(
            "TEXT:", element.get_text(" ", strip=True),
            "| ARIA:", element.get("aria-label"),
            "| ATTRIBUTES:", element.attrs
        )

    print("\n--- MORE CITIES BUTTONS ---")

    for element in soup.select('[data-cy="event-dates-more-places"]'):
        print(element)

    print("\n--- CITY-RELATED BUTTONS ---")

    for element in soup.find_all("button"):
        text = element.get_text(" ", strip=True)
        if text and any(word in text.lower() for word in [
            "more", "city", "london", "birmingham",
            "edinburgh", "belfast", "ruislip"
        ]):
            print(text, "|", element.attrs)

    print("\nCITY DISCOVERY CHECK COMPLETE")
