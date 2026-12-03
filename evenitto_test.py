import requests
import re

URL = "https://evenitto.com/gb/en/movies/king?city=london"


def test_evenitto_page():
    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    html = response.text

    matches = list(re.finditer(r'"name"\s*:\s*"King"', html))

    print("STATUS:", response.status_code)
    print("EXACT KING ENTRIES:", len(matches))

    for number, match in enumerate(matches, 1):
        start = max(0, match.start() - 1500)
        end = min(len(html), match.end() + 3000)

        print(f"\n========== KING ENTRY {number} ==========")
        print(html[start:end])


if __name__ == "__main__":
    test_evenitto_page()