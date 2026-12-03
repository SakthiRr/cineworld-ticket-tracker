

import csv
import requests
from bs4 import BeautifulSoup
from datetime import datetime


BASE_URL = "https://evenitto.com/gb/en/movies/king"
DATE = "2026-12-24"

UK_CITIES = [
    "belfast",
    "birmingham",
    "brighton",
    "bristol",
    "cardiff",
    "edinburgh",
    "glasgow",
    "leeds",
    "liverpool",
    "london",
    "manchester",
    "newcastle",
    "nottingham",
    "oxford",
    "sheffield",
    "york"
]


def clean_text(element):
    if not element:
        return ""
    return " ".join(element.get_text(" ", strip=True).split())


def main():
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    expected_date = datetime.strptime(
        DATE, "%Y-%m-%d"
    ).strftime("%A %d %B")

    expected_date = expected_date.replace(" 0", " ")

    all_records = []

    print("KING - UK CINEWORLD LISTINGS")
    print("REQUESTED DATE:", expected_date)
    print("CITIES TO CHECK:", len(UK_CITIES))
    print("=" * 60)

    for city in UK_CITIES:
        print("\nCITY:", city.upper())

        try:
            response = requests.get(
                BASE_URL,
                params={"city": city, "day": DATE},
                headers=headers,
                timeout=30
            )

            print("HTTP STATUS:", response.status_code)

            if response.status_code != 200:
                print("SKIPPED: Page request failed")
                continue

            soup = BeautifulSoup(response.text, "html.parser")

            selected_city = soup.select_one(
                '[data-cy="event-dates-place"][aria-pressed="true"]'
            )

            returned_city = clean_text(selected_city)
            print("RETURNED CITY:", returned_city or "NOT FOUND")

            city_check = city.replace("-", " ").lower()

            if city_check not in returned_city.lower():
                print("SKIPPED: City selection mismatch")
                continue

            selected_date = soup.select_one(
                '[data-cy="event-dates-day"][aria-pressed="true"]'
            )

            returned_date = (
                selected_date.get("aria-label", "")
                if selected_date else ""
            )

            print("REQUESTED DATE:", expected_date)
            print("RETURNED DATE:", returned_date or "NOT FOUND")

            if expected_date.lower() not in returned_date.lower():
                print("SKIPPED: DATE MISMATCH")
                continue

            venue_nodes = soup.select(
                '[data-cy="event-dates-venue"]'
            )

            cineworld_count = 0
            city_showtime_count = 0

            for venue in venue_nodes:
                venue_name = clean_text(venue)

                if "cineworld" not in venue_name.lower():
                    continue

                cineworld_count += 1

                # Find the nearest parent containing this venue's slots.
                container = venue
                slots = []

                for _ in range(5):
                    slots = container.select(
                        '[data-cy="event-dates-slot"]'
                    )

                    venue_count = len(
                        container.select(
                            '[data-cy="event-dates-venue"]'
                        )
                    )

                    if slots and venue_count <= 1:
                        break

                    if container.parent:
                        container = container.parent
                    else:
                        break

                print("\nCINEMA:", venue_name)

                if not slots:
                    print("  No showtime elements found")
                    continue

                for slot in slots:
                    showtime = clean_text(slot)

                    if not showtime:
                        continue

                    city_showtime_count += 1

                    print("  SHOWTIME:", showtime)

                    all_records.append({
                        "date": DATE,
                        "city": city,
                        "cinema": venue_name,
                        "showtime": showtime
                    })

            print("\nCINEWORLD VENUES:", cineworld_count)
            print("CINEWORLD SHOWTIME ENTRIES:", city_showtime_count)

            if cineworld_count == 0:
                print("NO CINEWORLD VENUES FOUND")

        except Exception as error:
            print("ERROR:", error)

    output_file = "king_uk_cineworld_2026-12-24.csv"

    with open(output_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["date", "city", "cinema", "showtime"]
        )
        writer.writeheader()
        writer.writerows(all_records)

    print("\n" + "=" * 60)
    print("UK CITY SCAN COMPLETE")
    print("TOTAL CINEWORLD SHOWTIME ENTRIES:", len(all_records))
    print("CSV CREATED:", output_file)


if __name__ == "__main__":
    main()
