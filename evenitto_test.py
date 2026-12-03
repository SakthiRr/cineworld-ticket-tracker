import requests
import re

BASE = "https://evenitto.com/gb/en/venues/cineworld-london-ilford"


def test_evenitto_page():
    for page in [1, 2]:
        url = BASE if page == 1 else BASE + "?page=2#events"

        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=30
        )

        print("\nPAGE:", page)
        print("STATUS:", response.status_code)
        print("PAGE SIZE:", len(response.text))

        matches = list(re.finditer(r"king", response.text, re.IGNORECASE))
        print("KING MENTIONS:", len(matches))

        for match in matches[:8]:
            start = max(0, match.start() - 400)
            end = min(len(response.text), match.end() + 700)

            print("\n--- KING DETAILS ---")
            print(response.text[start:end])


if __name__ == "__main__":
    test_evenitto_page()