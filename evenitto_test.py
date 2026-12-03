
import requests
from bs4 import BeautifulSoup


def main():
    url = "https://evenitto.com/gb/en/movies/king"

    response = requests.get(
        url,
        params={"city": "london", "day": "2026-12-24"},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("STATUS:", response.status_code)

    soup = BeautifulSoup(response.text, "html.parser")

    venues = soup.select('[data-cy="event-dates-venue"]')

    print("VENUES FOUND:", len(venues))

    for venue in venues:
        venue_text = venue.get_text(" ", strip=True)

        if "cineworld" not in venue_text.lower():
            continue

        print("\n" + "=" * 60)
        print("CINEMA:", venue_text)

        print("\nVENUE HTML:")
        print(venue.prettify()[:12000])

        break

    print("\nINSPECTION COMPLETE")


if __name__ == "__main__":
    main()
