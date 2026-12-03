import requests
import json
from bs4 import BeautifulSoup

BASE = "https://evenitto.com/gb/en/venues/cineworld-london-ilford"


def extract_events(data, events):
    if isinstance(data, dict):
        if data.get("@type") == "Event":
            events.append(data)

        for value in data.values():
            extract_events(value, events)

    elif isinstance(data, list):
        for item in data:
            extract_events(item, events)


def test_evenitto_page():
    all_events = []

    for page in [1, 2]:
        url = BASE if page == 1 else BASE + "?page=2"

        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=30
        )

        print("\nPAGE:", page, "STATUS:", response.status_code)

        soup = BeautifulSoup(response.text, "html.parser")

        for script in soup.find_all(
            "script",
            type="application/ld+json"
        ):
            try:
                data = json.loads(script.string or script.get_text())
                extract_events(data, all_events)
            except Exception:
                continue

    print("\nTOTAL EVENTS:", len(all_events))
    print("\nEXACT KING MATCHES:")

    matches = [
        event for event in all_events
        if event.get("name", "").strip().lower() == "king"
    ]

    print("MATCH COUNT:", len(matches))

    for event in matches:
        print("\nTITLE:", event.get("name"))
        print("DATE:", event.get("startDate"))
        print("URL:", event.get("url"))


if __name__ == "__main__":
    test_evenitto_page()