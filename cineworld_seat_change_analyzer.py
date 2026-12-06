
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

SEAT_FILE = Path("data/realtime/live/seat_history.jsonl")
PRICE_FILE = Path("data/pricing/live/price_history.jsonl")

REPORT_DIR = Path("data/reports/live")
CSV_FILE = REPORT_DIR / "seat_change_report.csv"
JSON_FILE = REPORT_DIR / "seat_change_report.json"


def parse_time(value):
    if not value:
        return datetime.min.replace(tzinfo=timezone.utc)

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except (ValueError, TypeError):
        return datetime.min.replace(tzinfo=timezone.utc)


def read_jsonl(path):
    records = []

    if not path.exists():
        print("File not found:", path)
        return records

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, 1):
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                print("Skipped invalid JSON:", path, line_number)

    return records


def get_name(value):
    if isinstance(value, dict):
        return str(value.get("text", "")).strip()

    return str(value or "").strip()


def get_standard_adult_price(record):
    candidates = []

    for ticket in record.get("ticket_prices", []):
        name = get_name(ticket.get("name")).lower()
        restrictions = ticket.get("restrictions") or []
        voucher_codes = ticket.get("voucher_type_codes") or []

        if not name.startswith("adult"):
            continue

        if ticket.get("is_default") is not True:
            continue

        if restrictions:
            continue

        if ticket.get("restricted_to_members") is True:
            continue

        if ticket.get("third_party_member_scheme_id"):
            continue

        if voucher_codes:
            continue

        price = ticket.get("price_including_tax")

        if not isinstance(price, (int, float)) or price <= 0:
            continue

        candidates.append({
            "name": get_name(ticket.get("name")),
            "price": float(price)
        })

    if not candidates:
        return None, "No eligible standard Adult price"

    exact = [
        item for item in candidates
        if item["name"].lower() == "adult"
    ]

    if exact:
        candidates = exact

    unique_prices = sorted({
        item["price"] for item in candidates
    })

    if len(unique_prices) != 1:
        return None, "Multiple Adult prices - ambiguous"

    selected = candidates[0]

    return selected["price"], selected["name"]


def load_latest_prices():
    records = read_jsonl(PRICE_FILE)
    latest = {}

    for record in records:
        show_id = record.get("showtime_id")

        if not show_id:
            continue

        current = latest.get(show_id)

        if (
            current is None
            or parse_time(record.get("captured_at"))
            >= parse_time(current.get("captured_at"))
        ):
            latest[show_id] = record

    prices = {}

    for show_id, record in latest.items():
        price, basis = get_standard_adult_price(record)

        prices[show_id] = {
            "adult_price_gbp": price,
            "adult_price_basis": basis,
            "price_captured_at": record.get("captured_at")
        }

    return prices


def count_statuses(statuses):
    return dict(Counter(statuses.values()))


def analyze_showtime(snapshots, prices):
    rows = []
    previous = None

    for current in snapshots:
        statuses = current.get("seat_statuses") or {}
        counts = count_statuses(statuses)

        sold = counts.get("Sold", 0)
        available = counts.get("Available", 0)
        house = counts.get("House", 0)
        broken = counts.get("Broken", 0)
        unknown = sum(
            count for status, count in counts.items()
            if status not in {
                "Sold", "Available", "House", "Broken"
            }
        )

        denominator = sold + available

        occupancy = (
            round(sold / denominator * 100, 2)
            if denominator else None
        )

        newly_sold = 0
        reopened = 0
        changed_to_house = 0
        changed_to_available = 0
        changed_to_other = 0
        changed_seats = 0
        net_sold_change = None

        if previous is not None:
            old_statuses = previous.get("seat_statuses") or {}

            for seat_id in set(old_statuses) & set(statuses):
                old = old_statuses[seat_id]
                new = statuses[seat_id]

                if old == new:
                    continue

                changed_seats += 1

                if new == "Sold" and old != "Sold":
                    newly_sold += 1

                if old == "Sold" and new == "Available":
                    reopened += 1

                if new == "House" and old != "House":
                    changed_to_house += 1

                if new == "Available" and old != "Available":
                    changed_to_available += 1

                if new not in {
                    "Sold", "Available", "House", "Broken"
                }:
                    changed_to_other += 1

            old_sold = sum(
                1 for value in old_statuses.values()
                if value == "Sold"
            )

            net_sold_change = sold - old_sold

        show_id = current.get("showtime_id")
        price_info = prices.get(show_id, {})
        adult_price = price_info.get("adult_price_gbp")

        gross_proxy = (
            round(sold * adult_price, 2)
            if adult_price is not None else None
        )

        change_gross_proxy = (
            round(net_sold_change * adult_price, 2)
            if (
                net_sold_change is not None
                and adult_price is not None
            )
            else None
        )

        row = {
            "target_film": current.get("target_film"),
            "film": current.get("film"),
            "cinema": current.get("cinema"),
            "cinema_id": current.get("cinema_id"),
            "business_date": current.get("business_date"),
            "showtime_id": show_id,
            "starts_at": current.get("starts_at"),
            "captured_at": current.get("captured_at"),
            "previous_captured_at": (
                previous.get("captured_at")
                if previous else None
            ),
            "total_seats": current.get(
                "total_seats", len(statuses)
            ),
            "sold_status_seats": sold,
            "available_seats": available,
            "house_seats": house,
            "broken_seats": broken,
            "unknown_seats": unknown,
            "occupancy_percent": occupancy,
            "newly_sold": newly_sold,
            "reopened": reopened,
            "changed_to_house": changed_to_house,
            "changed_to_available": changed_to_available,
            "changed_to_other": changed_to_other,
            "changed_seats": changed_seats,
            "net_sold_change": net_sold_change,
            "adult_price_gbp": adult_price,
            "adult_price_basis": price_info.get(
                "adult_price_basis"
            ),
            "price_captured_at": price_info.get(
                "price_captured_at"
            ),
            "gross_proxy_gbp": gross_proxy,
            "change_gross_proxy_gbp": change_gross_proxy,
            "comparison_available": previous is not None
        }

        rows.append(row)
        previous = current

    return rows


def main():
    print("=" * 60)
    print("CINEWORLD SEAT-CHANGE ANALYZER")
    print("=" * 60)

    seat_records = read_jsonl(SEAT_FILE)

    if not seat_records:
        raise RuntimeError("No seat history records found.")

    prices = load_latest_prices()

    grouped = defaultdict(dict)

    for record in seat_records:
        show_id = record.get("showtime_id")
        captured_at = record.get("captured_at")

        if not show_id or not captured_at:
            continue

        # Keep one record for each showtime and capture timestamp.
        grouped[show_id][captured_at] = record

    all_rows = []

    for show_id, captures in grouped.items():
        snapshots = sorted(
            captures.values(),
            key=lambda item: parse_time(item.get("captured_at"))
        )

        all_rows.extend(
            analyze_showtime(snapshots, prices)
        )

    all_rows.sort(
        key=lambda row: (
            row.get("business_date") or "",
            row.get("film") or "",
            row.get("cinema") or "",
            row.get("starts_at") or "",
            row.get("captured_at") or ""
        )
    )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    if all_rows:
        with CSV_FILE.open(
            "w", newline="", encoding="utf-8-sig"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(all_rows[0].keys())
            )
            writer.writeheader()
            writer.writerows(all_rows)

    latest_by_show = {}

    for row in all_rows:
        latest_by_show[row["showtime_id"]] = row

    latest_rows = list(latest_by_show.values())

    summary = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "seat_history_records": len(seat_records),
        "unique_screenings": len(latest_rows),
        "snapshot_analysis_rows": len(all_rows),
        "screenings_with_adult_price": sum(
            1 for row in latest_rows
            if row["adult_price_gbp"] is not None
        ),
        "screenings_without_adult_price": sum(
            1 for row in latest_rows
            if row["adult_price_gbp"] is None
        ),
        "latest_screening_totals": {
            "sold_status_seats": sum(
                row["sold_status_seats"]
                for row in latest_rows
            ),
            "available_seats": sum(
                row["available_seats"]
                for row in latest_rows
            ),
            "house_seats": sum(
                row["house_seats"]
                for row in latest_rows
            ),
            "broken_seats": sum(
                row["broken_seats"]
                for row in latest_rows
            ),
            "newly_sold_since_previous_capture": sum(
                row["newly_sold"]
                for row in latest_rows
                if row["comparison_available"]
            ),
            "reopened_since_previous_capture": sum(
                row["reopened"]
                for row in latest_rows
                if row["comparison_available"]
            )
        },
        "latest_screenings": latest_rows,
        "important_note": (
            "Seat statuses are observations, not verified paid "
            "transactions. Adult-price gross values are indicative "
            "proxies, not confirmed box-office revenue. Net changes "
            "compare the current and previous captured seat maps."
        )
    }

    JSON_FILE.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\nANALYSIS SUMMARY")
    print("=" * 60)
    print("Seat history records:", len(seat_records))
    print("Unique screenings:", len(latest_rows))
    print("Snapshot analysis rows:", len(all_rows))
    print(
        "Screenings with Adult price:",
        summary["screenings_with_adult_price"]
    )
    print(
        "Screenings without Adult price:",
        summary["screenings_without_adult_price"]
    )
    print(
        "Latest Sold-status seats:",
        summary["latest_screening_totals"]["sold_status_seats"]
    )
    print(
        "Newly Sold since previous capture:",
        summary["latest_screening_totals"][
            "newly_sold_since_previous_capture"
        ]
    )
    print(
        "Reopened since previous capture:",
        summary["latest_screening_totals"][
            "reopened_since_previous_capture"
        ]
    )
    print("\nCSV:", CSV_FILE)
    print("JSON:", JSON_FILE)
    print("Finished:", summary["generated_at"])


if __name__ == "__main__":
    main()
