
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://evenitto.com"

KEYWORDS = [
    "api/out",
    "ticketHref",
    "window.open",
    "location.href",
    "location.assign",
    "redirect"
]


def main():
    response = requests.get(
        BASE + "/gb/en/movies/king",
        params={"city": "london", "day": "2026-12-24"},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("PAGE STATUS:", response.status_code)

    soup = BeautifulSoup(response.text, "html.parser")
    scripts = soup.find_all("script", src=True)

    print("JAVASCRIPT FILES:", len(scripts))

    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    matches = 0

    for script in scripts:
        script_url = urljoin(BASE, script["src"])

        try:
            result = session.get(script_url, timeout=30)

            if result.status_code != 200:
                continue

            content = result.text

            found = [
                word for word in KEYWORDS
                if word.lower() in content.lower()
            ]

            if not found:
                continue

            matches += 1

            print("\n" + "=" * 60)
            print("FILE:", script_url)
            print("STATUS:", result.status_code)
            print("MATCHES:", ", ".join(found))

            for word in found:
                position = content.lower().find(word.lower())

                print("\nCONTEXT:", word)
                print(
                    content[
                        max(0, position - 400):
                        position + 1200
                    ]
                )

        except requests.RequestException as error:
            print("DOWNLOAD ERROR:", script_url, error)

    print("\nMATCHING JAVASCRIPT FILES:", matches)
    print("INSPECTION COMPLETE")


if __name__ == "__main__":
    main()
