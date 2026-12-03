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
        r'api/[a-z]{2}/[a-z]{2}/[^"\\ ]+',
        r'"[^"]*screen[^"]*"',
        r'"[^"]*venue[^"]*"',
        r'"[^"]*film[^"]*"',
        r'"[^"]*show[^"]*"'
    ]

    for pattern in patterns:
        matches = re.findall(pattern, html, re.IGNORECASE)

        print("\nPATTERN:", pattern)
        print("COUNT:", len(matches))

        for match in matches[:15]:
            print(match)


if __name__ == "__main__":
    test_evenitto_page()