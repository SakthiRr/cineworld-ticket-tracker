
import csv
import json
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timezone

TARGET_DATE = "2026-12-06"

SEAT_FILE = Path(
    f"data/realtime/multi_movie/{TARGET_DATE}.jsonl"
)

PRICE_FILE = Path(
    f"data/pricing/{TARGET_DATE}_all.jsonl"
)

OUTPUT_DIR = Path("data/reports")
CSV_FILE = OUTPUT_DIR / f"{TARGET_DATE}_sales_analysis.csv"
JSON_FILE = OUTPUT_DIR / f"{TARGET_DATE}_sales_analysis.json"


def read_jsonl(path):
    records = []

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with open(path, encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def ticket_name(item):
    name = item.get("name")

    if isinstance(name, dict):
        return name.get("text", "")

    return name or ""


def get_standard_adult_price(price_record):
    candidates = []

    for item in price_record.get("ticket_prices", []):
        if ticket_name(item).strip().lower() != "adult":
            continue

        restrictions = item.get("restrictions") or []

        if restrictions:
            continue

        if item.get("is_default") is not True:
            continue

        if item.get("restricted_to_members") is True:
            continue

        if item.get("third_party_member_scheme_id"):
            continue

        if item.get("voucher_type_codes"):
            continue

        value = item.get("price_including_tax")

        if isinstance(value, (int, float)) and value > 0:
            candidates.append(value)

    if not candidates:
        return None

    return min(candidates)


def main():
    print("=" * 65)
    print("CINEWORLD - SEAT AND PRICE ANALYZER")
    print("Business date:", TARGET_DATE)
    print("=" * 65)

    seat_records = read_jsonl(SEAT_FILE)
    price_records = read_jsonl(PRICE_FILE)

    # Keep the latest captured seat map for each screening.
    screenings = {}

    for record in seat_records:
        show_id = record.get("showtime_id")

        if not show_id:
            continue

        previous = screenings.get(show_id)

        if (
            previous is None
            or record.get("captured_at", "")
            >= previous.get("captured_at", "")
        ):
            screenings[show_id] = record

    # Keep the latest price capture for each screening.
    prices = {}

    for record in price_records:
        show_id = record.get("showtime_id")

        if not show_id:
            continue

        previous = prices.get(show_id)

        if (
            previous is None
            or record.get("captured_at", "")
            >= previous.get("captured_at", "")
        ):
            prices[show_id] = record

    rows = []
    film_summary = defaultdict(
        lambda: {
            "screenings": 0,
            "seats": Counter(),
            "priced_screenings": 0,
            "missing_price_screenings": 0,
            "adult_price_proxy_total": 0.0
        }
    )

    for show_id, show in sorted(screenings.items()):
        statuses = Counter(
            (show.get("seat_statuses") or {}).values()
        )

        sold = statuses.get("Sold", 0)
        available = statuses.get("Available", 0)
        house = statuses.get("House", 0)
        broken = statuses.get("Broken", 0)
        unknown = sum(
            count for status, count in statuses.items()
            if status not in {
                "Sold", "Available", "House", "Broken"
            }
        )

        price_record = prices.get(show_id)
        adult_price = (
            get_standard_adult_price(price_record)
            if price_record else None
        )

        if adult_price is not None:
            price_status = "Standard Adult price captured"
            gross_proxy = round(sold * adult_price, 2)
        else:
            price_status = "Adult price unavailable"
            gross_proxy = None

        occupancy_denominator = sold + available

        occupancy = (
            round(sold / occupancy_denominator * 100, 2)
            if occupancy_denominator else None
        )

        film = show.get("target_film") or show.get("film") or "Unknown"

        row = {
            "business_date": TARGET_DATE,
            "film": film,
            "cinema": show.get("cinema"),
            "cinema_id": show.get("cinema_id"),
            "showtime_id": show_id,
            "starts_at_utc": show.get("starts_at"),
            "seat_map_captured_at": show.get("captured_at"),
            "total_seats": show.get("total_seats"),
            "sold_status_seats": sold,
            "available_seats": available,
            "house_seats": house,
            "broken_seats": broken,
            "unknown_seats": unknown,
            "observed_occupancy_percent": occupancy,
            "standard_adult_price_gbp": adult_price,
            "price_status": price_status,
            "adult_price_gross_proxy_gbp": gross_proxy,
            "gross_basis": (
                "Sold-status seats x standard Adult face price; "
                "proxy only, not confirmed revenue"
                if gross_proxy is not None
                else "Not calculated - Adult price unavailable"
            )
        }

        rows.append(row)

        summary = film_summary[film]
        summary["screenings"] += 1

        for status, count in statuses.items():
            summary["seats"][status] += count

        if gross_proxy is not None:
            summary["priced_screenings"] += 1
            summary["adult_price_proxy_total"] += gross_proxy
        else:
            summary["missing_price_screenings"] += 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    fieldnames = list(rows[0].keys()) if rows else []

    with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if fieldnames:
            writer.writeheader()
            writer.writerows(rows)

    summary_output = {
        "business_date": TARGET_DATE,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "unique_screenings": len(rows),
        "price_records_available": len(prices),
        "screenings_with_standard_adult_price": sum(
            1 for row in rows
            if row["standard_adult_price_gbp"] is not None
        ),
        "screenings_without_standard_adult_price": sum(
            1 for row in rows
            if row["standard_adult_price_gbp"] is None
        ),
        "important_note": (
            "Sold-status seats are observed seat-map statuses, "
            "not verified paid transactions. Adult-price totals "
            "are indicative proxies, not confirmed box-office revenue."
        ),
        "films": {}
    }

    for film, data in film_summary.items():
        seats = data["seats"]
        sold = seats.get("Sold", 0)
        available = seats.get("Available", 0)
        denominator = sold + available

        summary_output["films"][film] = {
            "screenings": data["screenings"],
            "sold_status_seats": sold,
            "available_seats": available,
            "house_seats": seats.get("House", 0),
            "broken_seats": seats.get("Broken", 0),
            "observed_occupancy_percent": (
                round(sold / denominator * 100, 2)
                if denominator else None
            ),
            "screenings_with_adult_price": data["priced_screenings"],
            "screenings_without_adult_price": data[
                "missing_price_screenings"
            ],
            "adult_price_gross_proxy_gbp": round(
                data["adult_price_proxy_total"], 2
            )
        }

    with open(JSON_FILE, "w", encoding="utf-8") as file:
        json.dump(summary_output, file, indent=2, ensure_ascii=False)

    print("\nANALYSIS SUMMARY")
    print("-" * 65)
    print("Unique screenings:", len(rows))
    print(
        "Screenings with Adult price:",
        summary_output["screenings_with_standard_adult_price"]
    )
    print(
        "Screenings without Adult price:",
        summary_output["screenings_without_standard_adult_price"]
    )

    for film, data in summary_output["films"].items():
        print("\nFilm:", film)
        print("Screenings:", data["screenings"])
        print("Sold-status seats:", data["sold_status_seats"])
        print("Available seats:", data["available_seats"])
        print("Observed occupancy:", data["observed_occupancy_percent"], "%")
        print(
            "Adult-price gross proxy: £",
            data["adult_price_gross_proxy_gbp"]
        )

    print("\nCSV report:", CSV_FILE)
    print("JSON summary:", JSON_FILE)
    print("Finished:", datetime.now(timezone.utc).isoformat())


if __name__ == "__main__":
    main()
