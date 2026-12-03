
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://evenitto.com"
MOVIE_URL = BASE + "/gb/en/movies/king"


def main():
    session = requests.Session()

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-GB,en;q=0.9"
    }

    session.headers.update(headers)

    page = session.get(
        MOVIE_URL,
        params={"city": "london", "day": "2026-12-24"},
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
                break

    if not target:
        print("ERROR: Screening link not found")
        return

    print("SCREENING LINK FOUND: YES")
    print("SESSION COOKIES:", list(session.cookies.keys()))

    print("\nREQUESTING REDIRECT LINK")

    result = session.get(
        target,
        headers={
            "Referer": page.url,
            "Accept": "text/html,application/xhtml+xml,*/*"
        },
        allow_redirects=False,
        timeout=30
    )

    print("STATUS:", result.status_code)
    print("FINAL URL:", result.url)
    print("CONTENT TYPE:", result.headers.get("Content-Type"))
    print("LOCATION HEADER:", result.headers.get("Location"))
    print("SERVER:", result.headers.get("Server"))
    print("REDIRECT HISTORY:", len(result.history))
    print("SET-COOKIE NAMES:", [
        cookie.name for cookie in result.cookies
    ])

    print("\nRESPONSE BODY PREVIEW:")
    print(result.text[:3000])

    print("\nDIAGNOSTIC COMPLETE")


if __name__ == "__main__":
    main()
