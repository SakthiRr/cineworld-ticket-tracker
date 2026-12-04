
import json
import time
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter

from bs4 import BeautifulSoup
from curl_cffi import requests


# ============================================================
# CONFIGURATION
# ============================================================

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

TARGET_DATE = "2026-12-24"

REQUEST_INTERVAL = 10
MAX_ATTEMPTS = 3
RETRY_DELAYS = [30, 60]

DATA_DIR = Path("data")
SNAPSHOT_DIR = DATA_DIR / "snapshots"
FAILURE_DIR = DATA_DIR / "failures"

SNAPSHOT_FILE = SNAPSHOT_DIR / f"{TARGET_DATE}.jsonl"
FAILURE_FILE = FAILURE_DIR / f"{TARGET_DATE}.jsonl"


# ============================================================
# GENERAL HELPERS
# ============================================================

def utc_now():
    return datetime.now(timezone.utc).isoformat()


def prepare_storage():
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    FAILURE_DIR.mkdir(parents=True, exist_ok=True)


def append_jsonl(path, record):
    with open(path, "a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
        file.flush()


def load_latest_snapshots():
    latest = {}

    if not SNAPSHOT_FILE.exists():
        return latest

    with open(SNAPSHOT_FILE, "r", encoding="utf-8") as file:
        for line in file:
            try:
                record = json.loads(line)
                show_id = record.get("showtime_id")

                if show_id and record.get("seat_statuses"):
                    latest[show_id] = record

            except (json.JSONDecodeError, TypeError):
                continue

    return latest


# ============================================================
# GUEST TOKEN
# ============================================================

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


# ============================================================
# SHOWTIME DISCOVERY
# ============================================================

def discover_shows(session, headers):
    print("\nDiscovering Cineworld screenings...")
    print("Target business date:", TARGET_DATE)

    response = session.get(
        API_BASE + "sites",
        headers=headers,
        timeout=30
    )

    print("Cinema API HTTP status:", response.status_code)

    if response.status_code != 200:
        raise RuntimeError("Unable to retrieve Cineworld cinema list.")

    sites = response.json().get("sites", [])

    print("Cinema records returned:", len(sites))

    shows = []
    seen_ids = set()

    for index, site in enumerate(sites, start=1):
        site_id = str(site.get("id", "")).zfill(3)

        try:
            result = session.get(
                API_BASE + f"showtimes/by-business-date/{TARGET_DATE}",
                params={"siteIds": site_id},
                headers=headers,
                timeout=30
            )

            if result.status_code != 200:
                print(
                    "Discovery failed:",
                    site_id,
                    "HTTP",
                    result.status_code
                )
                time.sleep(0.2)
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
                        "cinema": site.get("name", {}).get(
                            "text", "Unknown"
                        ),
                        "showtime_id": show_id,
                        "film": film_name
                    })

        except Exception as error:
            print(
                "Discovery error:",
                site_id,
                type(error).__name__
            )

        time.sleep(0.2)

    return shows


# ============================================================
# SEAT API
# ============================================================

def fetch_seat_map(session, headers, show):
    show_id = show["showtime_id"]

    response = session.get(
        API_BASE + f"showtimes/{show_id}/seat-availability",
        headers=headers,
        timeout=30
    )

    if response.status_code == 429:
        print("HTTP 429: Cloudflare rate limit detected.")
        print("Retry-After:", response.headers.get("Retry-After"))
        return "RATE_LIMIT", None

    if response.status_code != 200:
        print("Seat API HTTP status:", response.status_code)

        if response.status_code >= 500:
            return "RETRY", None

        return "FAILED", None

    try:
        payload = response.json()
    except ValueError:
        print("Invalid JSON response.")
        return "RETRY", None

    seats = payload.get("seatAvailabilities", [])

    if not isinstance(seats, list) or not seats:
        print("No individual seat records returned.")
        return "RETRY", None

    seat_statuses = {}

    for seat in seats:
        seat_id = seat.get("seatId") or seat.get("id")
        status = seat.get("status", "Unknown")

        if seat_id:
            seat_statuses[str(seat_id)] = status

    if not seat_statuses:
        print("No usable seat IDs returned.")
        return "RETRY", None

    counts = Counter(seat_statuses.values())

    record = {
        "collected_at": utc_now(),
        "target_date": TARGET_DATE,
        "cinema": show["cinema"],
        "film": show["film"],
        "showtime_id": show_id,
        "total_seats": len(seat_statuses),
        "available": counts.get("Available", 0),
        "sold": counts.get("Sold", 0),
        "broken": counts.get("Broken", 0),
        "house": counts.get("House", 0),
        "other": sum(
            count for status, count in counts.items()
            if status not in ("Available", "Sold", "Broken", "House")
        ),
        "cache_status": response.headers.get(
            "CF-Cache-Status", "Unknown"
        ),
        "seat_statuses": seat_statuses
    }

    return "SUCCESS", record


def collect_with_retry(session, headers, show):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(
            f"Request attempt {attempt}/{MAX_ATTEMPTS}"
        )

        try:
            status, record = fetch_seat_map(
                session,
                headers,
                show
            )

        except Exception as error:
            print("Request error:", type(error).__name__)
            status, record = "RETRY", None

        if status == "SUCCESS":
            return status, record

        if status == "RATE_LIMIT":
            return status, None

        if status == "FAILED":
            return status, None

        if attempt < MAX_ATTEMPTS:
            delay = RETRY_DELAYS[min(attempt - 1, len(RETRY_DELAYS) - 1)]

            print(f"Retrying after {delay} seconds...")
            time.sleep(delay)

    return "FAILED", None


# ============================================================
# SNAPSHOT COMPARISON
# ============================================================

def compare_with_previous(previous, current):
    if not previous:
        return {
            "baseline": True,
            "compared_seats": 0,
            "newly_sold": 0,
            "newly_available": 0,
            "other_changes": 0,
            "unmatched_previous": 0,
            "unmatched_current": 0
        }

    old_seats = previous.get("seat_statuses", {})
    new_seats = current.get("seat_statuses", {})

    common_ids = set(old_seats) & set(new_seats)

    newly_sold = 0
    newly_available = 0
    other_changes = 0

    for seat_id in common_ids:
        old_status = old_seats[seat_id]
        new_status = new_seats[seat_id]

        if old_status == new_status:
            continue

        if old_status == "Available" and new_status == "Sold":
            newly_sold += 1

        elif old_status == "Sold" and new_status == "Available":
            newly_available += 1

        else:
            other_changes += 1

    return {
        "baseline": False,
        "compared_seats": len(common_ids),
        "newly_sold": newly_sold,
        "newly_available": newly_available,
        "other_changes": other_changes,
        "unmatched_previous": len(set(old_seats) - set(new_seats)),
        "unmatched_current": len(set(new_seats) - set(old_seats))
    }


# ============================================================
# MAIN PRODUCTION COLLECTOR
# ============================================================

def main():
    prepare_storage()

    session = requests.Session(impersonate="chrome")

    print("=" * 60)
    print("CINEWORLD UK PRODUCTION SEAT TRACKER")
    print("TARGET DATE:", TARGET_DATE)
    print("REQUEST INTERVAL:", REQUEST_INTERVAL, "seconds")
    print("MAX ATTEMPTS:", MAX_ATTEMPTS)
    print("STARTED:", utc_now())
    print("=" * 60)

    successful = 0
    failed = 0
    rate_limited = False

    try:
        token = get_token(session)

        if not token:
            raise RuntimeError("Unable to obtain guest token.")

        headers = {
            "Authorization": f"Bearer {token}",
            "Connect-Region-Code": "GB",
            "Accept": "application/json",
            "Origin": "https://web.cineworld.co.uk",
            "Referer": "https://web.cineworld.co.uk/"
        }

        shows = discover_shows(session, headers)

        print("\nKing screenings discovered:", len(shows))

        if not shows:
            raise RuntimeError("No King screenings discovered.")

        print("Loading previous snapshots...")
        latest_snapshots = load_latest_snapshots()

        print(
            "Previous screening records:",
            len(latest_snapshots)
        )

        for index, show in enumerate(shows, start=1):
            show_id = show["showtime_id"]

            print("\n" + "-" * 55)
            print(f"SCREENING {index}/{len(shows)}")
            print("Cinema:", show["cinema"])
            print("Film:", show["film"])
            print("Showtime ID:", show_id)

            if index > 1:
                print(f"Waiting {REQUEST_INTERVAL} seconds...")
                time.sleep(REQUEST_INTERVAL)

            status, record = collect_with_retry(
                session,
                headers,
                show
            )

            if status == "RATE_LIMIT":
                rate_limited = True

                append_jsonl(FAILURE_FILE, {
                    "failed_at": utc_now(),
                    "cinema": show["cinema"],
                    "film": show["film"],
                    "showtime_id": show_id,
                    "reason": "HTTP 429 rate limit"
                })

                print("Stopping collection to respect rate limits.")
                break

            if status != "SUCCESS":
                failed += 1

                append_jsonl(FAILURE_FILE, {
                    "failed_at": utc_now(),
                    "cinema": show["cinema"],
                    "film": show["film"],
                    "showtime_id": show_id,
                    "reason": "Request failed after retries"
                })

                print("Screening recorded as failed.")
                continue

            previous = latest_snapshots.get(show_id)

            comparison = compare_with_previous(
                previous,
                record
            )

            record["comparison_with_previous"] = comparison

            # Save immediately after each successful screening.
            append_jsonl(SNAPSHOT_FILE, record)

            # Update in-memory latest snapshot for this show.
            latest_snapshots[show_id] = record

            successful += 1

            print("Total seats:", record["total_seats"])
            print("Available:", record["available"])
            print("Sold:", record["sold"])
            print("Broken:", record["broken"])
            print("House:", record["house"])
            print("Cache:", record["cache_status"])

            if comparison["baseline"]:
                print("Comparison: First historical baseline")
            else:
                print(
                    "Newly sold:",
                    comparison["newly_sold"]
                )
                print(
                    "Newly available:",
                    comparison["newly_available"]
                )
                print(
                    "Other changes:",
                    comparison["other_changes"]
                )

        print("\n" + "=" * 60)
        print("PRODUCTION COLLECTION SUMMARY")
        print("=" * 60)
        print("Target date:", TARGET_DATE)
        print("Screenings discovered:", len(shows))
        print("Successful snapshots:", successful)
        print("Failed screenings:", failed)
        print("Rate limited:", rate_limited)
        print("Snapshot history:", SNAPSHOT_FILE)
        print("Failure history:", FAILURE_FILE)
        print("Finished:", utc_now())

        if rate_limited:
            print("RESULT: STOPPED DUE TO RATE LIMIT")
        elif failed:
            print("RESULT: COMPLETED WITH FAILED SCREENINGS")
        else:
            print("RESULT: COLLECTION COMPLETED")

    finally:
        session.close()


if __name__ == "__main__":
    main()
