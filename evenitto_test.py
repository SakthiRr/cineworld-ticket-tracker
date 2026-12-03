
import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin


BASE = "https://evenitto.com"
MOVIE_URL = BASE + "/gb/en/movies/king"


def decode_destination(html):
    match = re.search(r'var d="([0-9a-f]+)"', html)

    if not match:
        return None

    encrypted = match.group(1)
    key = (101 * 111 + 87) % 256

    decoded = bytearray()

    for i in range(0, len(encrypted), 2):
        value = int(encrypted[i:i + 2], 16)
        value ^= (key + i * 7) % 256
        decoded.append(value)

    return decoded.decode("utf-8")


def main():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0"
    })

    page = session.get(
        MOVIE_URL,
        params={
            "city": "london",
            "day": "2026-12-24"
        },
        timeout=30
    )

    print("MOVIE PAGE STATUS:", page.status_code)

    soup = BeautifulSoup(page.text, "html.parser")

    target = None

    for venue in soup.select('[data-cy="event-dates-venue"]'):
        name = venue.get_text(" ", strip=True)

        if "Cineworld London Hounslow" in name:
            link = venue.select_one(
                '[data-cy="event-dates-slot"][href]'
            )

            if link:
                target = urljoin(BASE, link["href"])
                print("CINEMA:", name)
                print("SHOWTIME:", link.get_text(" ", strip=True))
                break

    if not target:
        print("ERROR: Screening link not found")
        return

    print("\nREQUESTING EVENITTO LINK")

    result = session.get(
        target,
        allow_redirects=False,
        timeout=30
    )

    print("EVENITTO STATUS:", result.status_code)

    destination = decode_destination(result.text)

    if destination:
        print("\nDECODE SUCCESSFUL")
        print("CINEWORLD DESTINATION:")
        print(destination)
    else:
        print("\nDECODE FAILED")
        print("Expected encoded destination was not found.")

    print("\nDIAGNOSTIC COMPLETE")


if __name__ == "__main__":
    main()
