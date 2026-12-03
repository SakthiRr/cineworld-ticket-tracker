
import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin


BASE = "https://evenitto.com"
MOVIE_URL = BASE + "/gb/en/movies/king"


def decode_destination(html):
    match = re.search(
        r'var d="([0-9a-f]+)",k=\((\d+)\*(\d+)\+(\d+)\)%256',
        html
    )

    if not match:
        print("Could not find the expected challenge pattern.")
        print("RESPONSE PREVIEW:", html[:1000])
        return None

    encrypted = match.group(1)
    a = int(match.group(2))
    b = int(match.group(3))
    c = int(match.group(4))

    key = (a * b + c) % 256

    decoded = bytearray()

    for i in range(0, len(encrypted), 2):
        value = int(encrypted[i:i + 2], 16)
        value ^= (key + i * 7) % 256
        decoded.append(value)

    print("EXTRACTED KEY:", key)
    print("DECODED BYTE PREVIEW:", bytes(decoded[:30]))

    try:
        return decoded.decode("utf-8")
    except UnicodeDecodeError:
        print("UTF-8 decoding failed.")
        print("DECODED HEX:", decoded.hex())
        return None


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

    result = session.get(
        target,
        allow_redirects=False,
        timeout=30
    )

    print("CHALLENGE STATUS:", result.status_code)

    destination = decode_destination(result.text)

    if destination:
        print("\nDECODED DESTINATION:")
        print(destination)
    else:
        print("\nDESTINATION NOT DECODED")

    print("\nDIAGNOSTIC COMPLETE")


if __name__ == "__main__":
    main()
