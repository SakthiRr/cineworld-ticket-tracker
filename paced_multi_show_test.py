
import json
import time
from datetime import datetime, timezone
from collections import Counter

from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

TARGET_DATE = "2026-12-24"

TEST_LIMIT = 20
START_INDEX = 10
REQUEST_INTERVAL = 10

OUTPUT_FILE = "paced_seat_results.json"


def get_token(session):
    print("Fetching Cineworld guest token...")

    response = session.get(HOME_URL, timeout=30)
    print("Homepage HTTP status:", response.status_code)

    if response.status_code not in (200, 404):
        return None

    soup = BeautifulSoup(response.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        print("Page data not found.")
        return None

    try:
        data = json.loads(script.string or script.get_text())
        token = data["props"]["pageProps"]["environment"]["gasToken"]
        print("Guest token obtained. Value hidden.")
        return token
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
    seen_ids = set()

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
                show_id = show.get("id")

                if (
                    "king" in film_name.lower()
                    and show_id
                    and show_id not in seen_ids
                ):
                    seen_ids.add(show_id)

                    shows.append({
                        "cinema": site.get("name", {}).get("text", "Unknown"),
                        "showtime_id": show_id,
                        "film": film_name
                    })

        except Exception as error:
            print("Discovery error:", type(error).__name__)

        time.sleep(0.2)

    return shows


def load_previous_results():
    try:
        with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_results(results):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)


def get_previous_snapshot(results, show_id):
    for record in reversed(results):
        if (
            record.get("showtime_id") == show_id
            and isinstance(record.get("seat_statuses"), dict)
        ):
            return record

    return None


def compare_seats(previous, current):
    if not previous:
        print("Comparison: BASELINE - no previous individual-seat snapshot.")
        return {
            "compared_seats": 0,
            "newly_sold": 0,
            "newly_available": 0,
            "other_changes": 0
        }

    old_seats = previous.get("seat_statuses", {})

    common_ids = set(old_seats) & set(current)

    newly_sold = 0
    newly_available = 0
    other_changes = 0

    for seat_id in common_ids:
        old_status = old_seats[seat_id]
        new_status = current[seat_id]

        if old_status == new_status:
            continue

        if old_status == "Available" and new_status == "Sold":
            newly_sold += 1
        elif old_status == "Sold" and new_status == "Available":
            newly_available += 1
        else:
            other_changes += 1

    print("Previously compared seats:", len(common_ids))
    print("Newly changed to Sold:", newly_sold)
    print("Changed to Available:", newly_available)
    print("Other status changes:", other_changes)

    return {
        "compared_seats": len(common_ids),
        "newly_sold": newly_sold,
        "newly_available": newly_available,
        "other_changes": other_changes
    }


def collect_seats(session, headers, show, previous_results):
    show_id = show["showtime_id"]

    # Normal endpoint - preview mode deliberately removed.
    response = session.get(
        API_BASE + f"showtimes/{show_id}/seat-availability",
        headers=headers,
        timeout=30
    )

    print("HTTP status:", response.status_code)

    if response.status_code == 429:
        print("CLOUDFLARE RATE LIMIT DETECTED")
        print("Retry-After:", response.headers.get("Retry-After"))
        print("Response:", response.text[:1000])
        return "RATE_LIMIT", None

    if response.status_code != 200:
        print("Seat request failed.")
        return "FAILED", None

    payload = response.json()
    seats = payload.get("seatAvailabilities", [])

    if not isinstance(seats, list) or not seats:
        print("No individual seat records returned.")
        return "FAILED", None

    seat_statuses = {}

    for seat in seats:
        seat_id = seat.get("seatId") or seat.get("id")
        status = seat.get("status", "Unknown")

        if seat_id:
            seat_statuses[str(seat_id)] = status

    if not seat_statuses:
        print("No usable seat IDs found.")
        return "FAILED", None

    counts = Counter(seat_statuses.values())

    previous = get_previous_snapshot(previous_results, show_id)
    changes = compare_seats(previous, seat_statuses)

    record = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "cinema": show["cinema"],
        "film": show["film"],
        "showtime_id": show_id,
        "total_seats": len(seat_statuses),
        "available": counts.get("Available", 0),
        "sold": counts.get("Sold", 0),
        "broken": counts.get("Broken", 0),
        "house": counts.get("House", 0),
        "cache_status": response.headers.get("CF-Cache-Status", "Unknown"),
        "changes": changes,
        "seat_statuses": seat_statuses
    }

    print("Total seats:", record["total_seats"])
    print("Available:", record["available"])
    print("Sold:", record["sold"])
    print("Broken:", record["broken"])
    print("House:", record["house"])
    print("Cache:", record["cache_status"])

    return "SUCCESS", record


def main():
    session = requests.Session(impersonate="chrome")

    print("=" * 55)
    print("CINEWORLD NORMAL SEAT TRACKING TEST")
    print("DATE:", TARGET_DATE)
    print("START INDEX:", START_INDEX)
    print("TEST LIMIT:", TEST_LIMIT)
    print("REQUEST INTERVAL:", REQUEST_INTERVAL)
    print("MODE: NORMAL - NOT PREVIEW")
    print("=" * 55)

    token = get_token(session)

    if not token:
        print("Unable to obtain guest token. Stopping.")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/"
    }

    shows = discover_shows(session, headers)

    print("\nKing screenings discovered:", len(shows))

    selected = shows[START_INDEX:START_INDEX + TEST_LIMIT]

    print("Screenings selected:", len(selected))

    if not selected:
        print("No screenings selected.")
        return

    results = load_previous_results()

    successful = 0
    failed = 0
    tested = 0
    rate_limited = False

    for index, show in enumerate(selected, start=1):

        if tested > 0:
            print(
                f"\nWaiting {REQUEST_INTERVAL} seconds "
                "before next request..."
            )
            time.sleep(REQUEST_INTERVAL)

        print("\n" + "-" * 45)
        print(f"SCREENING {index}/{len(selected)}")
        print("Cinema:", show["cinema"])
        print("Film:", show["film"])
        print("Showtime ID:", show["showtime_id"])

        try:
            status, record = collect_seats(
                session,
                headers,
                show,
                results
            )

            tested += 1

            if status == "RATE_LIMIT":
                failed += 1
                rate_limited = True
                print("Stopping collection to respect rate limit.")
                break

            if status == "FAILED":
                failed += 1
                continue

            results.append(record)
            successful += 1

            # Save every successful snapshot.
            save_results(results)

        except Exception as error:
            print("Request error:", type(error).__name__)
            failed += 1
            tested += 1

    print("\n" + "=" * 55)
    print("COLLECTION SUMMARY")
    print("=" * 55)
    print("Discovered:", len(shows))
    print("Selected:", len(selected))
    print("Actually tested:", tested)
    print("Successful:", successful)
    print("Failed:", failed)
    print("Rate limited:", rate_limited)
    print("Total saved snapshots:", len(results))
    print("Output file:", OUTPUT_FILE)

    if rate_limited:
        print("RESULT: STOPPED DUE TO RATE LIMIT")
    else:
        print("RESULT: COLLECTION FINISHED")


if __name__ == "__main__":
    main()
