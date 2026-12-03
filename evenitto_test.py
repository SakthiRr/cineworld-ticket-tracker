import requests
import re
from urllib.parse import urljoin

BASE = "https://evenitto.com"
PAGE = BASE + "/gb/en/movies/king?city=london"


def test_evenitto_page():
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    response = session.get(PAGE, timeout=30)

    scripts = re.findall(
        r'<script[^>]+src=["\']([^"\']+)',
        response.text,
        re.IGNORECASE
    )

    print("PAGE STATUS:", response.status_code)

    for script in scripts:
        script_url = urljoin(BASE, script)

        try:
            js = session.get(script_url, timeout=30).text

            matches = list(re.finditer(r'/api/', js, re.IGNORECASE))

            if matches:
                print("\nFILE:", script)
                print("API REFERENCES:", len(matches))

                for match in matches[:8]:
                    start = max(0, match.start() - 200)
                    end = min(len(js), match.end() + 350)
                    print("\n", js[start:end])

        except requests.RequestException as error:
            print("ERROR:", error)


if __name__ == "__main__":
    test_evenitto_page()