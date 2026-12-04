
import json
import time
from collections import Counter
from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"
TARGET_DATE = "2026-12-24"
TEST_LIMIT = 125


def main():
    session = requests.Session(impersonate="chrome")

    print("CINEWORLD MULTI-SCREEN SEAT TEST")
    print("DATE:", TARGET_DATE)
    print("=" * 45)

    home = session.get(HOME_URL, timeout=30)

    if home.status_code not in (200, 404):
        print("Homepage failed:", home.status_code)
        return

    soup = BeautifulSoup(home.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        print("Page data not found.")
        return

    try:
        data = json.loads(script.string or script.get_text())
        token = data["props"]["pageProps"]["environment"]["gasToken"]
    except (ValueError, KeyError, TypeError):
        print("Guest token unavailable.")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/",
    }

    response = session.get(
        API_BASE + "sites",
        headers=headers,
        timeout=30
    )

    if response.status_code != 200:
        print("Cinema API failed:", response.status_code)
        return

    sites = response.json().get("sites", [])
    shows = []

    for site in sites:
        site_id = str(site.get("id", "")).zfill(3)

        try:
            result = session.get(
                API_BASE + f"showtimes/by-business-date/{TARGET_DATE}",
                params={"siteIds": site_id},
                headers=headers,
                timeout=30
            )

            if result.status_code != 200:
                continue

            payload = result.json()
            films = {
                film.get("id"): film.get("title", {}).get("text", "")
                for film in payload.get("relatedData", {}).get("films", [])
            }

            for show in payload.get("showtimes", []):
                film_name = films.get(show.get("filmId"), "")

                if "king" in film_name.lower():
                    shows.append({
                        "cinema": site.get("name", {}).get("text", "Unknown"),
                        "showtime_id": show.get("id"),
                        "film": film_name
                    })

        except Exception:
            continue

        time.sleep(0.2)

    print("King screenings discovered:", len(shows))

    selected = shows[:TEST_LIMIT]
    print("Seat maps to test:", len(selected))

    successful = 0
    failed = 0
    tested = 0
    rate_limited = False

    for index, show in enumerate(selected, start=1):
        show_id = show["showtime_id"]

        print("\n" + "-" * 40)
        print(f"SCREENING {index}/{len(selected)}")
        print("Cinema:", show["cinema"])
        print("Showtime ID:", show_id)

        try:
            seat_response = session.get(
                API_BASE + f"showtimes/{show_id}/seat-availability",
                headers=headers,
                timeout=30
            )

            print("HTTP status:", seat_response.status_code)
            tested += 1

            if seat_response.status_code == 429:
                print(
                    "Retry-After:",
                    seat_response.headers.get("Retry-After", "Not provided")
                )

                print("Rate limit reached. Stopping further requests.")
                print("Response headers:")

                for key, value in seat_response.headers.items():
                    if "rate" in key.lower() or "retry" in key.lower():
                        print(key, ":", value)

                print("Response body:", seat_response.text[:1000])

                failed += 1
                rate_limited = True
                break

            if seat_response.status_code != 200:
                failed += 1
                continue

            result = seat_response.json()
            seats = result.get("seatAvailabilities", [])

            if not isinstance(seats, list) or not seats:
                print("No individual seat records returned.")
                failed += 1
                continue

            counts = Counter(
                seat.get("status", "Unknown")
                for seat in seats
            )

            print("Total seats:", len(seats))
            print("Available:", counts.get("Available", 0))
            print("Sold:", counts.get("Sold", 0))
            print("Broken:", counts.get("Broken", 0))
            print("House:", counts.get("House", 0))

            successful += 1

        except Exception as error:
            print("Request error:", type(error).__name__)
            failed += 1
            tested += 1

        time.sleep(1.0)

    print("\n" + "=" * 45)
    print("MULTI-SCREEN TEST SUMMARY")
    print("Discovered:", len(shows))
    print("Selected:", len(selected))
    print("Actually tested:", tested)
    print("Successful seat maps:", successful)
    print("Failed seat maps:", failed)
    print("Rate limited:", rate_limited)
    print("RESULT: MULTI-SCREEN TEST COMPLETE")


if __name__ == "__main__":
    main()
