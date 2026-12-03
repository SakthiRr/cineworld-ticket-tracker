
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
        return None

    encrypted = match.group(1)
    a, b, c = map(int, match.groups()[1:])
    key = (a * b + c) % 256

    decoded = bytearray()

    for i in range(0, len(encrypted), 2):
        value = int(encrypted[i:i + 2], 16)
        decoded.append(value ^ ((key + i * 7) % 256))

    try:
        return decoded.decode("utf-8")
    except UnicodeDecodeError:
        return None


def main():
    session = requests.Session()

    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": (
            "text/html,application/xhtml+xml,"
            "application/xml;q=0.9,*/*;q=0.8"
        ),
        "Accept-Language": "en-GB,en;q=0.9"
    })

    page = session.get(
        MOVIE_URL,
        params={
            "city": "london",
            "day": "2026-12-24"
        },
        timeout=30
    )

    print("EVENITTO STATUS:", page.status_code)

    soup = BeautifulSoup(page.text, "html.parser")
    target = None

    for venue in soup.select('[data-cy="event-dates-venue"]'):
        if "Cineworld London Hounslow" in venue.get_text(" ", strip=True):
            link = venue.select_one(
                '[data-cy="event-dates-slot"][href]'
            )

            if link:
                challenge_url = urljoin(BASE, link["href"])
                break
    else:
        print("ERROR: Screening link not found")
        return

    challenge = session.get(
        challenge_url,
        allow_redirects=False,
        timeout=30
    )

    destination = decode_destination(challenge.text)

    if not destination:
        print("ERROR: Could not decode Cineworld URL")
        return

    print("DECODED CINEWORLD URL:", destination)

    print("\nREQUESTING CINEWORLD SEAT MAP")

    response = session.get(
        destination,
        headers={
            "Referer": "https://evenitto.com/",
            "Accept": "text/html,application/xhtml+xml,*/*"
        },
        timeout=30
    )

    print("CINEWORLD STATUS:", response.status_code)
    print("FINAL URL:", response.url)
    print("CONTENT TYPE:", response.headers.get("Content-Type"))
    print("SERVER:", response.headers.get("Server"))
    print("HTML SIZE:", len(response.text))

    print("\nPAGE TITLE:")
    title = BeautifulSoup(
        response.text, "html.parser"
    ).title
    print(title.get_text(strip=True) if title else "No title")

    print("\nSEAT MAP CHECKS:")
    for marker in [
        "v-seat-picker-seat",
        "v-seat-picker-seat--available",
        "v-seat-picker-seat--unavailable",
        "v-seat-picker-seat--house"
    ]:
        print(marker, ":", response.text.count(marker))

    print("\nCLOUDFLARE CHECK:")
    print(
        "YES" if "Just a moment" in response.text
        or "challenge-platform" in response.text
        else "NO obvious challenge marker"
    )

    print("\nRESPONSE PREVIEW:")
    print(response.text[:1000])

    print("\nDIAGNOSTIC COMPLETE")


if __name__ == "__main__":
    main()
