import requests
import re

url = "https://evenitto.com/gb/en/movies/king?city=london"


def test_evenitto_page():
    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    html = response.text

    print("STATUS:", response.status_code)

    patterns = [
        r'"venueId"\s*:\s*"[^"]+"',
        r'"venue"\s*:\s*\{',
        r'"startsAt"\s*:\s*"[^"]+"',
        r'"bookingUrl"\s*:\s*"[^"]+"',
        r'"screeningId"\s*:\s*"[^"]+"',
        r'"movieId"\s*:\s*"[^"]+"'
    ]

    for pattern in patterns:
        matches = re.findall(pattern, html, re.IGNORECASE)
        print("\nPATTERN:", pattern)
        print("COUNT:", len(matches))

        for match in matches[:5]:
            print(match)


if __name__ == "__main__":
    test_evenitto_page()