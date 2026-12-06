
import json
import time
from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from collections import Counter

from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

CONFIG_FILE = Path("tracking/movies.json")
OUTPUT_DIR = Path("data/realtime/live")
OUTPUT_FILE = OUTPUT_DIR / "seat_history.jsonl"
FAILURE_FILE = OUTPUT_DIR / "seat_failures.jsonl"

UK_TZ = ZoneInfo("Europe/London")
DAYS_AHEAD = 2
REQUEST_DELAY = 10


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def save_jsonl(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_movies():
    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    movies = config.get("movies", [])

    if not movies:
        raise ValueError("No movies configured.")

    return [
        {
            "title": m["title"],
            "keywords": [k.lower() for k in m.get("keywords", [])]
        }
        for m in movies
        if m.get("title") and m.get("keywords")
    ]


def identify_movie(title, movies):
    title = title.lower()

    for movie in movies:
        if any(keyword in title for keyword in movie["keywords"]):
            return movie["title"]

    return None


def get_headers(session):
    print("Fetching Cineworld guest token...")

    response = session.get(HOME_URL, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        raise RuntimeError("Guest token data not found.")

    data = json.loads(script.string or script.get_text())
    token = data["props"]["pageProps"]["environment"]["gasToken"]

    return {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/"
    }


def get_dates():
    today = datetime.now(UK_TZ).date()

    return [
        (today + timedelta(days=i)).isoformat()
        for i in range(DAYS_AHEAD + 1)
    ]


def discover_screenings(session, headers, movies, business_date):
    sites_response = session.get(
        API_BASE + "sites",
        headers=headers,
        timeout=30
    )
    sites_response.raise_for_status()

    sites = sites_response.json().get("sites", [])
    discovered = {}
    failures = 0

    for site in sites:
        cinema_id = str(site.get("id", "")).zfill(3)
        cinema_name = site.get("name", {}).get("text", "Unknown")

        if not cinema_id.strip("0"):
            continue

        try:
            response = session.get(
                API_BASE + f"showtimes/by-business-date/{business_date}",
                params={"siteIds": cinema_id},
                headers=headers,
                timeout=30
            )

            if response.status_code != 200:
                failures += 1
                continue

            payload = response.json()

            films = {
                film.get("id"): film.get("title", {}).get("text", "")
                for film in payload.get("relatedData", {}).get("films", [])
            }

            for show in payload.get("showtimes", []):
                film_name = films.get(show.get("filmId"), "")
                target = identify_movie(film_name, movies)
                show_id = show.get("id")
                starts_at = show.get("schedule", {}).get("startsAt")

                if not target or not show_id or not starts_at:
                    continue

                discovered[show_id] = {
                    "target_film": target,
                    "film": film_name,
                    "cinema": cinema_name,
                    "cinema_id": cinema_id,
                    "showtime_id": show_id,
                    "business_date": business_date,
                    "starts_at": starts_at,
                    "booking_url": (
                        "https://web.cineworld.co.uk/order/showtimes/"
                        + show_id + "/seats"
                    )
                }

        except Exception as error:
            failures += 1
            print("Discovery error:", cinema_name, type(error).__name__)

        time.sleep(0.15)

    return list(discovered.values()), len(sites), failures


def capture_seats(session, headers, show):
    response = session.get(
        API_BASE + f"showtimes/{show['showtime_id']}/seat-availability",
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

    counts = Counter(statuses.values())

    record = {
        **show,
        "captured_at": utc_now(),
        "total_seats": len(statuses),
        "seat_statuses": statuses,
        "status_counts": dict(counts),
        "cache_status": response.headers.get(
            "CF-Cache-Status", "Unknown"
        )
    }

    return "SUCCESS", record


def main():
    movies = load_movies()
    dates = get_dates()

    print("=" * 60)
    print("CINEWORLD CONFIGURABLE SEAT TRACKER")
    print("Movies:", [m["title"] for m in movies])
    print("Dates:", dates)
    print("=" * 60)

    session = requests.Session(impersonate="chrome")

    try:
        headers = get_headers(session)
        all_screenings = {}
        cinema_count = 0
        discovery_failures = 0

        for date in dates:
            print("\nDiscovering:", date)

            shows, cinemas, failures = discover_screenings(
                session, headers, movies, date
            )

            cinema_count = max(cinema_count, cinemas)
            discovery_failures += failures

            for show in shows:
                all_screenings[show["showtime_id"]] = show

            print("Matching screenings:", len(shows))
            print("Discovery failures:", failures)

        now = datetime.now(timezone.utc)
        upcoming = []

        for show in all_screenings.values():
            start = datetime.fromisoformat(
                show["starts_at"].replace("Z", "+00:00")
            )

            if start > now:
                upcoming.append(show)

        upcoming.sort(key=lambda x: x["starts_at"])

        print("\nUnique screenings:", len(all_screenings))
        print("Upcoming screenings:", len(upcoming))

        successful = 0
        failed = 0
        reasons = Counter()

        for index, show in enumerate(upcoming, 1):
            if index > 1:
                time.sleep(REQUEST_DELAY)

            print(
                f"\n{index}/{len(upcoming)}",
                show["film"],
                "|",
                show["cinema"],
                "|",
                show["showtime_id"]
            )

            try:
                status, record = capture_seats(
                    session, headers, show
                )

                if status == "SUCCESS":
                    save_jsonl(OUTPUT_FILE, record)
                    successful += 1
                    print("Seats returned:", record["total_seats"])
                    print("Status counts:", record["status_counts"])
                    print("Cache:", record["cache_status"])

                else:
                    failed += 1
                    reasons[status] += 1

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
                reason = type(error).__name__
                reasons[reason] += 1

                save_jsonl(FAILURE_FILE, {
                    **show,
                    "failed_at": utc_now(),
                    "reason": reason
                })

                print("Seat-map error:", reason)

        print("\n" + "=" * 60)
        print("SEAT TRACKER SUMMARY")
        print("=" * 60)
        print("Cinemas returned:", cinema_count)
        print("Dates checked:", len(dates))
        print("Unique screenings:", len(all_screenings))
        print("Upcoming screenings:", len(upcoming))
        print("Successful seat maps:", successful)
        print("Failed seat maps:", failed)
        print("Discovery failures:", discovery_failures)
        print("Failure reasons:", dict(reasons))
        print("History:", OUTPUT_FILE)
        print("Finished:", utc_now())

    finally:
        session.close()


if __name__ == "__main__":
    main()
