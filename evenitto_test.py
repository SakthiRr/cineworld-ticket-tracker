import csv
import requests
from bs4 import BeautifulSoup

URL = "https://evenitto.com/gb/en/movies/king?city=london"


def test_evenitto_page():
    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("STATUS:", response.status_code)

    if response.status_code != 200:
        print("Could not load the Evenitto page.")
        return

    soup = BeautifulSoup(response.text, "html.parser")

    # Find the selected screening date
    selected_day = soup.select_one(
        '[data-cy="event-dates-day"][aria-pressed="true"]'
    )

    screening_date = (
        selected_day.get("aria-label", "")
        if selected_day else "Unknown"
    )

    print("SELECTED DATE:", screening_date)

    rows = []
    venues = set()

    venue_blocks = soup.select('[data-cy="event-dates-venue"]')

    for venue_block in venue_blocks:
        heading = venue_block.select_one("h3")

        if not heading:
            continue

        venue_name = heading.get_text(" ", strip=True)
        venues.add(venue_name)

        slots = venue_block.select(
            '[data-cy="event-dates-slot"]'
        )

        for slot in slots:
            time_element = slot.select_one("b")

            showtime = (
                time_element.get_text(strip=True)
                if time_element else ""
            )

            booking_url = slot.get("href", "")

            rows.append({
                "date": screening_date,
                "cinema": venue_name,
                "showtime": showtime,
                "booking_url": booking_url
            })

    with open(
        "king_london_showtimes.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "date",
                "cinema",
                "showtime",
                "booking_url"
            ]
        )
        writer.writeheader()
        writer.writerows(rows)

    cineworld_venues = [
        venue for venue in venues
        if "cineworld" in venue.lower()
    ]

    print("\nTOTAL VENUES:", len(venues))
    print("CINEWORLD VENUES:", len(cineworld_venues))
    print("TOTAL SHOWTIMES:", len(rows))

    print("\nCINEMAS FOUND:")
    for venue in sorted(venues):
        print("-", venue)

    print("\nFIRST 10 SHOWTIMES:")
    for row in rows[:10]:
        print(
            row["cinema"],
            "|",
            row["showtime"],
            "|",
            row["booking_url"]
        )

    print("\nCSV CREATED: king_london_showtimes.csv")


if __name__ == "__main__":
    test_evenitto_page()