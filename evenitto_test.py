import requests
import json
from bs4 import BeautifulSoup


URL = "https://evenitto.com/gb/en/venues/cineworld-london-ilford"


def extract_events(data):
    if isinstance(data, dict):
        if data.get("@type") == "Event":
            print("\nEVENT:", data.get("name"))
            print("DATE:", data.get("startDate"))
            print("URL:", data.get("url"))

        for value in data.values():
            extract_events(value)

    elif isinstance(data, list):
        for item in data:
            extract_events(item)


def test_evenitto_page():
    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("STATUS:", response.status_code)

    soup = BeautifulSoup(response.text, "html.parser")

    scripts = soup.find_all(
        "script",
        type="application/ld+json"
    )

    print("JSON-LD BLOCKS:", len(scripts))

    for script in scripts:
        try:
            data = json.loads(script.string or script.get_text())
            extract_events(data)
        except Exception:
            continue


if __name__ == "__main__":
    test_evenitto_page()