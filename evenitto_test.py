import requests
import re
from urllib.parse import urljoin

BASE = "https://evenitto.com"
PAGE = BASE + "/gb/en/movies/king?city=london"


def test_evenitto_page():
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    response = session.get(PAGE, timeout=30)
    print("PAGE STATUS:", response.status_code)

    scripts = re.findall(
        r'<script[^>]+src=["\']([^"\']+)',
        response.text,
        re.IGNORECASE
    )

    print("JAVASCRIPT FILES:", len(scripts))

    keywords = [
        "screenings",
        "venues",
        "cinemas",
        "showtimes",
        "/api/",
        "graphql"
    ]

    for script in scripts:
        script_url = urljoin(BASE, script)

        try:
            result = session.get(script_url, timeout=30)

            if result.status_code != 200:
                continue

            js = result.text

            for keyword in keywords:
                matches = list(re.finditer(
                    re.escape(keyword),
                    js,
                    re.IGNORECASE
                ))

                if matches:
                    print("\nFILE:", script)
                    print("KEYWORD:", keyword)
                    print("MATCHES:", len(matches))

                    for match in matches[:2]:
                        start = max(0, match.start() - 150)
                        end = min(len(js), match.end() + 250)
                        print(js[start:end])

        except requests.RequestException as error:
            print("SCRIPT ERROR:", error)


if __name__ == "__main__":
    test_evenitto_page()