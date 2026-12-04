
import json
import time
from collections import Counter
from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

TARGET_DATE = "2026-12-24"
TEST_LIMIT = 10
REQUEST_INTERVAL = 10


def get_token(session):
    print("Fetching Cineworld guest token...")

    response = session.get(HOME_URL, timeout=30)

    print("Homepage HTTP status:", response.status_code)

    if response.status_code not in (200, 404):
        print("Homepage request failed.")
        return None

    soup = BeautifulSoup(response.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        print("Page data not found.")
        return None

    try:
        data = json.loads(script.string or script.get_text())
        return data["props"]["pageProps"]["environment"]["gasToken"]
    except (ValueError, KeyError, TypeError):
        print("Guest token unavailable.")
        return None


def discover_shows(session, headers):
    print("\nDiscovering Cineworld screenings...")

    response = session.get(
        API_BASE + "sites",
        headers=headers,
        timeout=30
    )

    print("Cinema API HTTP status:", response.status_code)

    if response.status_code != 200:
        return []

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
                print("Discovery failed for cinema:", site_id)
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

        except Exception as error:
            print("Discovery error:", type(error).__name__)

        time.sleep(0.2)

    return shows


def main():
    session = requests.Session(impersonate="chrome")

    print("=" * 55)
    print("CINEWORLD PACED MULTI-SHOW PREVIEW TEST")
    print("DATE:", TARGET_DATE)
    print("TEST LIMIT:", TEST_LIMIT)
    print("REQUEST INTERVAL:", REQUEST_INTERVAL, "seconds")
    print("=" * 55)

    token = get_token(session)

    if not token:
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/",
    }

    shows = discover_shows(session, headers)

    print("\nKing screenings discovered:", len(shows))

    selected = shows[:TEST_LIMIT]

    print("Screenings selected:", len(selected))

    if not selected:
        print("No screenings available for testing.")
        return

    successful = 0
    failed = 0
    tested = 0
    rate_limited = False

    for index, show in enumerate(selected, start=1):

        if index > 1:
            print(
                f"\nWaiting {REQUEST_INTERVAL} seconds "
                "before the next seat request..."
            )
            time.sleep(REQUEST_INTERVAL)

        show_id = show["showtime_id"]

        print("\n" + "-" * 45)
        print(f"SCREENING {index}/{len(selected)}")
        print("Cinema:", show["cinema"])
        print("Film:", show["film"])
        print("Showtime ID:", show_id)

        try:
            response = session.get(
                API_BASE + f"showtimes/{show_id}/seat-availability",
                params={"preview": "true"},
                headers=headers,
                timeout=30
            )

            tested += 1

            print("HTTP status:", response.status_code)

            if response.status_code == 429:
                print("CLOUDFLARE RATE LIMIT DETECTED")
                print(
                    "Retry-After header:",
                    response.headers.get("Retry-After", "Not provided")
                )
                print("Response:", response.text[:1000])

                failed += 1
                rate_limited = True
                break

            if response.status_code != 200:
                print("Seat request failed.")
                failed += 1
                continue

            result = response.json()
            seats = result.get("seatAvailabilities", [])

            if not isinstance(seats, list) or not seats:
                print("No individual seat records.")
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
            print(
                "Cloudflare cache:",
                response.headers.get("CF-Cache-Status", "Not provided")
            )

            successful += 1

        except Exception as error:
            print("Request error:", type(error).__name__)
            failed += 1

    print("\n" + "=" * 55)
    print("PACED MULTI-SHOW TEST SUMMARY")
    print("=" * 55)
    print("Discovered:", len(shows))
    print("Selected:", len(selected))
    print("Actually tested:", tested)
    print("Successful:", successful)
    print("Failed:", failed)
    print("Rate limited:", rate_limited)
    print("RESULT: TEST COMPLETE")


if __name__ == "__main__":
    main()
