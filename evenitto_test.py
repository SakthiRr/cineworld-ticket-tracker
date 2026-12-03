
import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin

PAGE_URL = (
    "https://web.cineworld.co.uk/"
    "order/showtimes/118-70727/seats"
    "?utm_source=evenitto&utm_medium=referral"
)

KEYWORDS = (
    "seat", "showtime", "availability",
    "screen", "order", "booking", "ticket"
)


def main():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
        "Referer": "https://evenitto.com/",
        "Accept-Language": "en-GB,en;q=0.9"
    })

    page = session.get(PAGE_URL, timeout=30)
    print("PAGE STATUS:", page.status_code)

    if page.status_code != 200:
        return

    soup = BeautifulSoup(page.text, "html.parser")
    scripts = [
        urljoin(PAGE_URL, tag["src"])
        for tag in soup.find_all("script", src=True)
    ]

    print("JAVASCRIPT FILES:", len(scripts))

    for script_url in scripts:
        filename = script_url.rsplit("/", 1)[-1]

        try:
            response = session.get(script_url, timeout=30)
            if response.status_code != 200:
                continue

            content = response.text

            matches = re.findall(
                r"""["']([^"'\\]{1,220})["']""",
                content
            )

            relevant = sorted(set(
                item for item in matches
                if "/" in item
                and any(word in item.lower() for word in KEYWORDS)
            ))

            if relevant:
                print("\n" + "=" * 60)
                print("FILE:", filename)
                print("POSSIBLE ROUTES:", len(relevant))

                for item in relevant[:100]:
                    print(item)

        except requests.RequestException as error:
            print("DOWNLOAD ERROR:", filename, error)

    print("\nAPI ROUTE SCAN COMPLETE")


if __name__ == "__main__":
    main()
