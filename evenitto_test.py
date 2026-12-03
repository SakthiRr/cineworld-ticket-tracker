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

    print("STATUS:", response.status_code)
    print("PAGE SIZE:", len(html))

    patterns = [
        r'"name"\s*:\s*"King"',
        r'"title"\s*:\s*"King"',
        r'"startDate"\s*:\s*"[^"]+"',
        r'"venue"\s*:\s*"[^"]+"',
        r'"screening"\s*:\s*"[^"]+"',
        r'"bookingUrl"\s*:\s*"[^"]+"',
        r'"eventUrl"\s*:\s*"[^"]+"'
    ]

    for pattern in patterns:
        matches = re.findall(pattern, html, re.IGNORECASE)

        print("\nPATTERN:", pattern)
        print("COUNT:", len(matches))

        for match in matches[:15]:
            print(match)

    print("\nNEXT.JS DATA MARKERS:")
    print("__next_f occurrences:", html.count("__next_f"))


if __name__ == "__main__":
    test_evenitto_page()