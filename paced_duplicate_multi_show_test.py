
import json
import time
from datetime import datetime, timezone
from collections import Counter

from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

TARGET_DATE = "2026-12-24"

START_INDEX = 10
TEST_LIMIT = 100
REQUEST_INTERVAL = 10
BETWEEN_COLLECTIONS_WAIT = 60

OUTPUT_FILE = "seat_movement_100_test.json"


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


def collect_snapshot(session, headers, show, collection_number):
    show_id = show["showtime_id"]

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
        print("No usable seat IDs returned.")
        return "FAILED", None

    counts = Counter(seat_statuses.values())

    record = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "collection_number": collection_number,
        "cinema": show["cinema"],
        "film": show["film"],
        "showtime_id": show_id,
        "total_seats": len(seat_statuses),
        "available": counts.get("Available", 0),
        "sold": counts.get("Sold", 0),
        "broken": counts.get("Broken", 0),
        "house": counts.get("House", 0),
        "cache_status": response.headers.get(
            "CF-Cache-Status", "Unknown"
        ),
        "seat_statuses": seat_statuses
    }

    print("Total seats:", record["total_seats"])
    print("Available:", record["available"])
    print("Sold:", record["sold"])
    print("Broken:", record["broken"])
    print("House:", record["house"])
    print("Cache:", record["cache_status"])

    return "SUCCESS", record


def compare_snapshots(first, second):
    old_seats = first["seat_statuses"]
    new_seats = second["seat_statuses"]

    common_ids = set(old_seats) & set(new_seats)

    newly_sold = []
    newly_available = []
    other_changes = []

    for seat_id in sorted(common_ids):
        old_status = old_seats[seat_id]
        new_status = new_seats[seat_id]

        if old_status == new_status:
            continue

        change = {
            "seat_id": seat_id,
            "old_status": old_status,
            "new_status": new_status
        }

        if old_status == "Available" and new_status == "Sold":
            newly_sold.append(change)

        elif old_status == "Sold" and new_status == "Available":
            newly_available.append(change)

        else:
            other_changes.append(change)

    return {
        "compared_seats": len(common_ids),
        "newly_sold": newly_sold,
        "newly_available": newly_available,
        "other_changes": other_changes,
        "unmatched_first_snapshot": len(set(old_seats) - set(new_seats)),
        "unmatched_second_snapshot": len(set(new_seats) - set(old_seats))
    }


def save_output(output):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=2, ensure_ascii=False)


def main():
    session = requests.Session(impersonate="chrome")

    print("=" * 60)
    print("CINEWORLD 100-SCREENING SEAT MOVEMENT TEST")
    print("DATE:", TARGET_DATE)
    print("START INDEX:", START_INDEX)
    print("SCREENINGS:", TEST_LIMIT)
    print("REQUEST INTERVAL:", REQUEST_INTERVAL)
    print("GAP BETWEEN COLLECTIONS:", BETWEEN_COLLECTIONS_WAIT)
    print("MODE: NORMAL")
    print("=" * 60)

    try:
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

        print("Selected screenings:", len(selected))

        if len(selected) < TEST_LIMIT:
            print("Not enough screenings found. Stopping.")
            return

        output = {
            "target_date": TARGET_DATE,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "screenings": [],
            "rate_limited": False
        }

        first_snapshots = {}
        second_snapshots = {}

        for collection_number in (1, 2):

            print("\n" + "=" * 60)
            print("COLLECTION", collection_number, "OF 2")
            print("=" * 60)

            if collection_number == 2:
                print(
                    f"\nWaiting {BETWEEN_COLLECTIONS_WAIT} seconds "
                    "before the second collection..."
                )
                time.sleep(BETWEEN_COLLECTIONS_WAIT)

            for index, show in enumerate(selected, start=1):

                print("\n" + "-" * 50)
                print(
                    f"COLLECTION {collection_number} - "
                    f"SCREENING {index}/{len(selected)}"
                )
                print("Cinema:", show["cinema"])
                print("Film:", show["film"])
                print("Showtime ID:", show["showtime_id"])

                if index > 1:
                    print(f"Waiting {REQUEST_INTERVAL} seconds...")
                    time.sleep(REQUEST_INTERVAL)

                try:
                    status, record = collect_snapshot(
                        session,
                        headers,
                        show,
                        collection_number
                    )

                except Exception as error:
                    print("Request error:", type(error).__name__)
                    status, record = "FAILED", None

                if status == "RATE_LIMIT":
                    output["rate_limited"] = True
                    break

                if status != "SUCCESS":
                    continue

                if collection_number == 1:
                    first_snapshots[show["showtime_id"]] = record
                else:
                    second_snapshots[show["showtime_id"]] = record

            if output["rate_limited"]:
                print("Stopping immediately because of rate limiting.")
                break

        print("\n" + "=" * 60)
        print("SEAT MOVEMENT COMPARISON")
        print("=" * 60)

        total_compared = 0
        total_newly_sold = 0
        total_newly_available = 0
        total_other_changes = 0

        for show in selected:
            show_id = show["showtime_id"]

            first = first_snapshots.get(show_id)
            second = second_snapshots.get(show_id)

            if not first or not second:
                print("\n", show["cinema"], "-", show_id)
                print("Comparison unavailable: missing snapshot.")
                continue

            comparison = compare_snapshots(first, second)

            output["screenings"].append({
                "cinema": show["cinema"],
                "film": show["film"],
                "showtime_id": show_id,
                "first_snapshot": first,
                "second_snapshot": second,
                "comparison": comparison
            })

            total_compared += comparison["compared_seats"]
            total_newly_sold += len(comparison["newly_sold"])
            total_newly_available += len(comparison["newly_available"])
            total_other_changes += len(comparison["other_changes"])

            print("\n", show["cinema"], "-", show_id)
            print("Seats compared:", comparison["compared_seats"])
            print("Newly Sold:", len(comparison["newly_sold"]))
            print("Newly Available:", len(comparison["newly_available"]))
            print("Other changes:", len(comparison["other_changes"]))

        output["finished_at"] = datetime.now(timezone.utc).isoformat()
        save_output(output)

        print("\n" + "=" * 60)
        print("FINAL SUMMARY")
        print("=" * 60)
        print("First collection:", len(first_snapshots))
        print("Second collection:", len(second_snapshots))
        print("Screenings compared:", len(output["screenings"]))
        print("Individual seats compared:", total_compared)
        print("Newly Sold:", total_newly_sold)
        print("Newly Available:", total_newly_available)
        print("Other status changes:", total_other_changes)
        print("Rate limited:", output["rate_limited"])
        print("Output file:", OUTPUT_FILE)

        if output["rate_limited"]:
            print("RESULT: STOPPED DUE TO RATE LIMIT")
        else:
            print("RESULT: TEST FINISHED")

    finally:
        session.close()


if __name__ == "__main__":
    main()
