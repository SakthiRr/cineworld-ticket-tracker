
import json
import time
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter

from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

TARGET_DATE = "2026-12-06"

TARGET_FILMS = {
    "Maatrubhumi": [
        "maatrubhumi",
        "maatrubhoomi",
    ],
    "Eetha": [
        "eetha",
    ],
}

DATA_DIR = Path("data/realtime/multi_movie")
SNAPSHOT_FILE = DATA_DIR / f"{TARGET_DATE}.jsonl"
FAILURE_FILE = DATA_DIR / f"{TARGET_DATE}_failures.jsonl"

DISCOVERY_DELAY = 0.2
SEAT_REQUEST_DELAY = 10


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def save_jsonl(path, record):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with open(path, "a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
        file.flush()


def identify_film(title):
    name = title.lower()

    for standard_name, keywords in TARGET_FILMS.items():
        if any(keyword in name for keyword in keywords):
            return standard_name

    return None


def get_token(session):
    print("Fetching Cineworld guest token...")

    response = session.get(HOME_URL, timeout=30)
    print("Homepage HTTP:", response.status_code)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        raise RuntimeError("Cineworld token data not found.")

    data = json.loads(script.string or script.get_text())

    return data["props"]["pageProps"]["environment"]["gasToken"]


def discover_screenings(session, headers):
    print("\nFetching Cineworld cinema list...")

    response = session.get(
        API_BASE + "sites",
        headers=headers,
        timeout=30
    )

    print("Cinema list HTTP:", response.status_code)
    response.raise_for_status()

    sites = response.json().get("sites", [])
    print("Cinemas returned:", len(sites))

    discovered = []
    seen_ids = set()
    checked = 0
    failed = 0

    for site in sites:
        site_id = str(site.get("id", "")).zfill(3)
        cinema_name = site.get("name", {}).get("text", "Unknown")

        if not site_id.strip("0"):
            continue

        try:
            result = session.get(
                API_BASE + f"showtimes/by-business-date/{TARGET_DATE}",
                params={"siteIds": site_id},
                headers=headers,
                timeout=30
            )

            if result.status_code != 200:
                failed += 1
                print(
                    "Discovery failed:",
                    cinema_name,
                    result.status_code
                )
                time.sleep(DISCOVERY_DELAY)
                continue

            payload = result.json()

            films = {
                film.get("id"): film.get("title", {}).get("text", "")
                for film in payload.get("relatedData", {}).get("films", [])
            }

            for show in payload.get("showtimes", []):
                film_name = films.get(show.get("filmId"), "")
                matched_film = identify_film(film_name)
                show_id = show.get("id")

                if not matched_film or not show_id:
                    continue

                if show_id in seen_ids:
                    continue

                seen_ids.add(show_id)

                discovered.append({
                    "target_film": matched_film,
                    "film": film_name,
                    "cinema": cinema_name,
                    "cinema_id": site_id,
                    "showtime_id": show_id,
                    "starts_at": show.get("schedule", {}).get("startsAt"),
                    "booking_url": (
                        "https://web.cineworld.co.uk/order/showtimes/"
                        + str(show_id) + "/seats"
                    )
                })

            checked += 1

        except Exception as error:
            failed += 1
            print(
                "Error checking",
                cinema_name,
                type(error).__name__
            )

        time.sleep(DISCOVERY_DELAY)

    discovered.sort(key=lambda item: item.get("starts_at") or "")

    counts = Counter(item["target_film"] for item in discovered)

    print("\nDISCOVERY SUMMARY")
    print("Cinemas checked:", checked)
    print("Failed cinema requests:", failed)
    print("Total matching screenings:", len(discovered))

    for film_name in TARGET_FILMS:
        print(f"{film_name} screenings:", counts.get(film_name, 0))

    for show in discovered:
        print(
            show["target_film"],
            "|",
            show["cinema"],
            "|",
            show["starts_at"],
            "|",
            show["showtime_id"]
        )

    return discovered


def capture_seat_map(session, headers, show):
    show_id = show["showtime_id"]

    response = session.get(
        API_BASE + f"showtimes/{show_id}/seat-availability",
        headers=headers,
        timeout=30
    )

    if response.status_code == 429:
        return "RATE_LIMIT", None

    if response.status_code != 200:
        return f"HTTP_{response.status_code}", None

    payload = response.json()
    seats = payload.get("seatAvailabilities", [])

    if not isinstance(seats, list) or not seats:
        return "NO_SEATS", None

    statuses = {}

    for seat in seats:
        seat_id = seat.get("seatId") or seat.get("id")

        if seat_id:
            statuses[str(seat_id)] = seat.get("status", "Unknown")

    if not statuses:
        return "NO_SEATS", None

    record = {
        **show,
        "captured_at": utc_now(),
        "total_seats": len(statuses),
        "seat_statuses": statuses,
        "cache_status": response.headers.get(
            "CF-Cache-Status", "Unknown"
        )
    }

    return "SUCCESS", record


def main():
    print("=" * 65)
    print("CINEWORLD - MAATRUBHUMI + EETHA MULTI-MOVIE TEST")
    print("Business date:", TARGET_DATE)
    print("Started:", utc_now())
    print("=" * 65)

    session = requests.Session(impersonate="chrome")

    try:
        token = get_token(session)

        headers = {
            "Authorization": f"Bearer {token}",
            "Connect-Region-Code": "GB",
            "Accept": "application/json",
            "Origin": "https://web.cineworld.co.uk",
            "Referer": "https://web.cineworld.co.uk/"
        }

        shows = discover_screenings(session, headers)

        if not shows:
            print("\nNo matching screenings were returned.")
            return

        successful = 0
        failed = 0

        print("\nSTARTING SEAT-MAP CAPTURES")

        for index, show in enumerate(shows, start=1):
            if index > 1:
                time.sleep(SEAT_REQUEST_DELAY)

            print("\nScreening", index, "of", len(shows))
            print("Film:", show["film"])
            print("Cinema:", show["cinema"])
            print("Showtime:", show["starts_at"])
            print("Showtime ID:", show["showtime_id"])

            try:
                status, record = capture_seat_map(
                    session,
                    headers,
                    show
                )

                if status == "SUCCESS":
                    save_jsonl(SNAPSHOT_FILE, record)
                    successful += 1

                    print("Seat map captured.")
                    print("Seats returned:", record["total_seats"])
                    print("Cache status:", record["cache_status"])

                else:
                    failed += 1

                    save_jsonl(FAILURE_FILE, {
                        **show,
                        "failed_at": utc_now(),
                        "reason": status
                    })

                    print("Capture result:", status)

                if status == "RATE_LIMIT":
                    print("Rate limit detected. Stopping safely.")
                    break

            except Exception as error:
                failed += 1

                save_jsonl(FAILURE_FILE, {
                    **show,
                    "failed_at": utc_now(),
                    "reason": type(error).__name__
                })

                print("Seat-map error:", type(error).__name__)

        print("\n" + "=" * 65)
        print("MULTI-MOVIE TEST SUMMARY")
        print("=" * 65)
        print("Screenings discovered:", len(shows))
        print("Successful seat maps:", successful)
        print("Failed seat maps:", failed)
        print("Snapshot file:", SNAPSHOT_FILE)
        print("Failure file:", FAILURE_FILE)
        print("Finished:", utc_now())

    finally:
        session.close()


if __name__ == "__main__":
    main()
