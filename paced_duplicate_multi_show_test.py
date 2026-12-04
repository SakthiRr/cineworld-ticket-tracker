
import json
import time
from datetime import datetime, timezone

from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

TARGET_DATE = "2026-12-24"

START_INDEX = 10
TEST_LIMIT = 125
REQUEST_INTERVAL = 10
BETWEEN_COLLECTIONS_WAIT = 60

OUTPUT_FILE = "seat_movement_100_test.json"


def get_token(session):
    response = session.get(HOME_URL, timeout=30)
    print("Homepage HTTP status:", response.status_code)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        raise RuntimeError("Could not find __NEXT_DATA__")

    data = json.loads(script.string or script.get_text())
    token = (
        data.get("props", {})
        .get("pageProps", {})
        .get("environment", {})
        .get("gasToken")
    )

    if not token:
        raise RuntimeError("Guest token not found")

    print("Guest token obtained. Value hidden.")
    return token


def get_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/",
    }


def discover_shows(session, token):
    headers = get_headers(token)

    response = session.get(
        API_BASE + "sites",
        headers=headers,
        timeout=30,
    )
    print("Cinema API HTTP status:", response.status_code)
    response.raise_for_status()

    data = response.json()

    if isinstance(data, list):
        sites = data
    else:
        sites = data.get("sites", [])

    shows = []
    failed = 0

    for site in sites:
        site_id = site.get("id") or site.get("siteId")
        cinema = site.get("name") or site.get("siteName", "Unknown")

        if not site_id:
            continue

        url = (
            API_BASE
            + f"showtimes/by-business-date/{TARGET_DATE}"
            + f"?siteIds={site_id}"
        )

        try:
            result = session.get(
                url,
                headers=headers,
                timeout=30,
            )
            result.raise_for_status()
            show_data = result.json()

            if isinstance(show_data, list):
                screenings = show_data
            else:
                screenings = show_data.get("showtimes", [])

            for show in screenings:
                film = show.get("film", {})
                title = film.get("title", "")

                if "king" not in title.lower():
                    continue

                show_id = show.get("id") or show.get("showtimeId")

                if not show_id:
                    continue

                shows.append({
                    "cinema": cinema,
                    "showtime_id": show_id,
                    "film": title,
                    "starts_at": (
                        show.get("startsAt")
                        or show.get("starts_at")
                    ),
                })

        except Exception as error:
            failed += 1
            print(f"Discovery failed for {cinema}: {error}")

    unique = {}
    for show in shows:
        unique[show["showtime_id"]] = show

    shows = list(unique.values())

    print("\nKing screenings discovered:", len(shows))
    print("Failed cinema requests:", failed)

    return shows


def fetch_seats(session, token, show):
    show_id = show["showtime_id"]

    response = session.get(
        API_BASE + f"showtimes/{show_id}/seat-availability",
        headers=get_headers(token),
        timeout=30,
    )

    print("HTTP status:", response.status_code)

    if response.status_code == 429:
        print("CLOUDFLARE RATE LIMIT. STOPPING.")
        return None, True

    response.raise_for_status()
    data = response.json()

    statuses = {}

    for seat in data.get("seatAvailabilities", []):
        seat_id = seat.get("seatId")
        status = seat.get("status")

        if seat_id and status:
            statuses[seat_id] = status

    return {
        "cinema": show["cinema"],
        "film": show["film"],
        "showtime_id": show_id,
        "starts_at": show.get("starts_at"),
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "total_seats": len(statuses),
        "available": sum(
            1 for s in statuses.values()
            if s.lower() == "available"
        ),
        "sold": sum(
            1 for s in statuses.values()
            if s.lower() == "sold"
        ),
        "broken": sum(
            1 for s in statuses.values()
            if s.lower() == "broken"
        ),
        "house": sum(
            1 for s in statuses.values()
            if s.lower() == "house"
        ),
        "seat_statuses": statuses,
    }, False


def collect(session, token, shows, collection_number):
    results = {}
    rate_limited = False

    print(f"\nCOLLECTION {collection_number}")
    print("=" * 60)

    for index, show in enumerate(shows, start=1):
        print(f"\nSCREENING {index}/{len(shows)}")
        print("Cinema:", show["cinema"])
        print("Showtime ID:", show["showtime_id"])

        try:
            result, limited = fetch_seats(session, token, show)

            if limited:
                rate_limited = True
                break

            results[show["showtime_id"]] = result

            print(
                "Seats:", result["total_seats"],
                "| Available:", result["available"],
                "| Sold:", result["sold"],
            )

        except Exception as error:
            print("Request failed:", error)

        if index < len(shows):
            print(f"Waiting {REQUEST_INTERVAL} seconds...")
            time.sleep(REQUEST_INTERVAL)

    return results, rate_limited


def compare_collections(first, second):
    newly_sold = 0
    newly_available = 0
    other_changes = 0
    seats_compared = 0

    print("\nSEAT MOVEMENT COMPARISON")
    print("=" * 60)

    for show_id, first_data in first.items():
        second_data = second.get(show_id)

        if not second_data:
            continue

        old = first_data["seat_statuses"]
        new = second_data["seat_statuses"]

        common = set(old) & set(new)

        sold = 0
        available = 0
        other = 0

        for seat_id in common:
            old_status = old[seat_id].lower()
            new_status = new[seat_id].lower()

            if old_status == new_status:
                continue

            if old_status == "available" and new_status == "sold":
                sold += 1
            elif old_status == "sold" and new_status == "available":
                available += 1
            else:
                other += 1

        seats_compared += len(common)
        newly_sold += sold
        newly_available += available
        other_changes += other

        print(
            first_data["cinema"], "-", show_id,
            "| Seats compared:", len(common),
            "| Newly Sold:", sold,
            "| Newly Available:", available,
            "| Other changes:", other,
        )

    print("\nTOTAL SEATS COMPARED:", seats_compared)
    print("Newly Sold:", newly_sold)
    print("Newly Available:", newly_available)
    print("Other status changes:", other_changes)


def main():
    print("CINEWORLD 100-SCREENING MOVEMENT TEST")
    print("DATE:", TARGET_DATE)
    print("START INDEX:", START_INDEX)
    print("SCREENINGS:", TEST_LIMIT)
    print("REQUEST INTERVAL:", REQUEST_INTERVAL)
    print("GAP BETWEEN COLLECTIONS:", BETWEEN_COLLECTIONS_WAIT)
    print("MODE: NORMAL")
    print("=" * 60)

    session = requests.Session(impersonate="chrome")

    first = {}
    second = {}
    limited_first = False
    limited_second = False

    try:
        token = get_token(session)
        shows = discover_shows(session, token)

        selected = shows[START_INDEX:START_INDEX + TEST_LIMIT]

        print("\nSelected screenings:", len(selected))

        if not selected:
            raise RuntimeError("No screenings selected")

        first, limited_first = collect(
            session, token, selected, 1
        )

        if not limited_first:
            print(
                f"\nWaiting {BETWEEN_COLLECTIONS_WAIT} seconds "
                "before collection 2..."
            )
            time.sleep(BETWEEN_COLLECTIONS_WAIT)

            second, limited_second = collect(
                session, token, selected, 2
            )

        if first and second:
            compare_collections(first, second)

        output = {
            "target_date": TARGET_DATE,
            "start_index": START_INDEX,
            "test_limit": TEST_LIMIT,
            "request_interval": REQUEST_INTERVAL,
            "between_collections_wait": BETWEEN_COLLECTIONS_WAIT,
            "first_collection": list(first.values()),
            "second_collection": list(second.values()),
            "rate_limited": limited_first or limited_second,
        }

        with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
            json.dump(output, file, indent=2)

        print("\nFINAL SUMMARY")
        print("=" * 60)
        print("First collection:", len(first))
        print("Second collection:", len(second))
        print("Screenings compared:", len(set(first) & set(second)))
        print("Rate limited:", output["rate_limited"])
        print("Output file:", OUTPUT_FILE)
        print("RESULT: TEST FINISHED")

    finally:
        session.close()


if __name__ == "__main__":
    main()
