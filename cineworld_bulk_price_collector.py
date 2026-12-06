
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

SOURCE_FILE = Path(
    f"data/realtime/multi_movie/{TARGET_DATE}.jsonl"
)

OUTPUT_DIR = Path("data/pricing")
OUTPUT_FILE = OUTPUT_DIR / f"{TARGET_DATE}_all.jsonl"
FAILURE_FILE = OUTPUT_DIR / f"{TARGET_DATE}_failures.jsonl"

REQUEST_DELAY = 1.0


def utc_now():
    return datetime.now(timezone.utc)


def save_jsonl(path, record):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(path, "a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
        file.flush()


def load_screenings():
    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Seat-map history not found: {SOURCE_FILE}"
        )

    screenings = {}

    with open(SOURCE_FILE, encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            record = json.loads(line)
            show_id = record.get("showtime_id")

            if show_id:
                screenings[show_id] = record

    now = utc_now()

    upcoming = [
        show for show in screenings.values()
        if show.get("starts_at")
        and datetime.fromisoformat(
            show["starts_at"].replace("Z", "+00:00")
        ) > now
    ]

    upcoming.sort(key=lambda x: x["starts_at"])

    print("Unique screenings in history:", len(screenings))
    print("Upcoming screenings:", len(upcoming))
    print("Past screenings skipped:", len(screenings) - len(upcoming))

    return upcoming


def get_headers(session):
    print("\nFetching Cineworld guest token...")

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


def collect_prices(session, headers, show):
    show_id = show["showtime_id"]

    url = API_BASE + f"showtimes/{show_id}/ticket-prices"

    response = session.get(
        url,
        headers=headers,
        timeout=30
    )

    if response.status_code != 200:
        return f"HTTP_{response.status_code}", None

    payload = response.json()

    ticket_types = (
        payload.get("relatedData", {}).get("ticketTypes", [])
    )

    type_lookup = {
        item["id"]: {
            "name": item.get("description"),
            "long_description": item.get("longDescription"),
            "type": item.get("type"),
            "is_child_ticket": item.get("isChildTicket"),
            "restricted_to_members": item.get(
                "isRestrictedToMembers"
            )
        }
        for item in ticket_types
        if item.get("id")
    }

    prices = []

    for item in payload.get("ticketPrices", []):
        ticket_id = item.get("ticketTypeId")
        price = item.get("price", {})
        booking_fee = item.get("bookingFee", {})

        prices.append({
            "ticket_type_id": ticket_id,
            **type_lookup.get(ticket_id, {}),
            "price_including_tax": price.get("valueIncludingTax"),
            "price_excluding_tax": price.get("valueExcludingTax"),
            "tax": price.get("tax"),
            "booking_fee_including_tax": booking_fee.get(
                "amountIncludingTax"
            ),
            "is_default": item.get("isDefault"),
            "restrictions": item.get("restrictions", []),
            "discount_id": item.get("discountId"),
            "discount": item.get("discount"),
            "third_party_member_scheme_id": item.get(
                "thirdPartyMemberSchemeId"
            ),
            "voucher_type_codes": item.get(
                "voucherTypeCodes", []
            )
        })

    record = {
        "showtime_id": show_id,
        "target_film": show.get("target_film"),
        "film": show.get("film"),
        "cinema": show.get("cinema"),
        "cinema_id": show.get("cinema_id"),
        "starts_at": show.get("starts_at"),
        "captured_at": utc_now().isoformat(),
        "http_status": response.status_code,
        "ticket_type_count": len(ticket_types),
        "price_entry_count": len(prices),
        "ticket_prices": prices
    }

    return "SUCCESS", record


def main():
    print("=" * 65)
    print("CINEWORLD - BULK TICKET PRICE COLLECTOR")
    print("Business date:", TARGET_DATE)
    print("Started:", utc_now().isoformat())
    print("=" * 65)

    shows = load_screenings()

    if not shows:
        print("\nNo upcoming screenings to price.")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    session = requests.Session(impersonate="chrome")

    try:
        headers = get_headers(session)

        successful = 0
        failed = 0
        price_entries = 0
        failure_counts = Counter()

        for index, show in enumerate(shows, start=1):
            if index > 1:
                time.sleep(REQUEST_DELAY)

            print(
                f"\nScreening {index}/{len(shows)}"
            )
            print("Film:", show.get("film"))
            print("Cinema:", show.get("cinema"))
            print("Showtime ID:", show["showtime_id"])

            try:
                status, record = collect_prices(
                    session,
                    headers,
                    show
                )

                if status == "SUCCESS":
                    save_jsonl(OUTPUT_FILE, record)
                    successful += 1
                    price_entries += record["price_entry_count"]

                    print("Price data captured.")
                    print("Ticket types:", record["ticket_type_count"])
                    print("Price entries:", record["price_entry_count"])

                else:
                    failed += 1
                    failure_counts[status] += 1

                    save_jsonl(FAILURE_FILE, {
                        "showtime_id": show["showtime_id"],
                        "film": show.get("film"),
                        "cinema": show.get("cinema"),
                        "starts_at": show.get("starts_at"),
                        "failed_at": utc_now().isoformat(),
                        "reason": status
                    })

                    print("Price capture result:", status)

            except Exception as error:
                failed += 1
                reason = type(error).__name__
                failure_counts[reason] += 1

                save_jsonl(FAILURE_FILE, {
                    "showtime_id": show["showtime_id"],
                    "failed_at": utc_now().isoformat(),
                    "reason": reason
                })

                print("Error:", reason)

        print("\n" + "=" * 65)
        print("BULK PRICING SUMMARY")
        print("=" * 65)
        print("Upcoming screenings:", len(shows))
        print("Successful price captures:", successful)
        print("Failed price captures:", failed)
        print("Total price entries:", price_entries)
        print("Failure reasons:", dict(failure_counts))
        print("Price history:", OUTPUT_FILE)
        print("Failure history:", FAILURE_FILE)
        print("Finished:", utc_now().isoformat())

    finally:
        session.close()


if __name__ == "__main__":
    main()
