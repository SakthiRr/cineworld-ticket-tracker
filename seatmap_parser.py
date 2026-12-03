
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from collections import Counter
import csv
import json
from pathlib import Path


SAMPLE_FILE = Path("avengers-seatmap-sample.html")


class SeatParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.seats = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()

        if tag == "svg" and "v-seat-picker-seat" in classes:
            label = attrs.get("aria-label", "")

            if "v-seat-picker-seat--available" in classes:
    status = "available"
            elif "v-seat-picker-seat--unavailable" in classes:
    status = "unavailable"
            else:
                status = "unknown"

            self.seats.append({
                "seat": label.split()[-1] if label else "",
                "label": label,
                "status": status,
                "house_seat": (
                    "v-seat-picker-seat--house" in classes
                )
            })


def main():
    print("CINEWORLD SEAT MAP PARSER")

    if not SAMPLE_FILE.exists():
        print("ERROR: Sample HTML file not found!")
        return

    raw = SAMPLE_FILE.read_bytes()
    message = BytesParser(policy=policy.default).parsebytes(raw)

    html = ""

    for part in message.walk():
        if part.get_content_type() == "text/html":
            html = part.get_content()
            break

    if not html:
        print("ERROR: HTML content not found!")
        return

    parser = SeatParser()
    parser.feed(html)

    seats = parser.seats

    counts = Counter(seat["status"] for seat in seats)

    result = {
        "total_detected": len(seats),
        "available": counts["available"],
        "unavailable": counts["unavailable"],
        "unknown": counts["unknown"],
        "house_seats": sum(
            seat["house_seat"] for seat in seats
        ),
        "seats": seats
    }

    with open("seatmap_report.csv", "w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "seat", "label", "status", "house_seat"
            ]
        )
        writer.writeheader()
        writer.writerows(seats)

    with open("seatmap_report.json", "w") as file:
        json.dump(result, file, indent=4)

    print("TOTAL SEATS:", result["total_detected"])
    print("AVAILABLE:", result["available"])
    print("UNAVAILABLE:", result["unavailable"])
    print("UNKNOWN:", result["unknown"])
    print("HOUSE SEATS:", result["house_seats"])
    print("CSV and JSON reports created successfully!")


if __name__ == "__main__":
    main()
      
