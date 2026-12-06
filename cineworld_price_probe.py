
import json
from pathlib import Path
from datetime import datetime, timezone

from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

# A showtime from our successful multi-movie capture
SHOWTIME_ID = "023-320317"

OUTPUT_DIR = Path("data/pricing")
OUTPUT_FILE = OUTPUT_DIR / f"{SHOWTIME_ID}.json"


def main():
    session = requests.Session(impersonate="chrome")

    try:
        print("Fetching Cineworld guest token...")

        response = session.get(HOME_URL, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        script = soup.select_one("script#__NEXT_DATA__")

        if not script:
            raise RuntimeError("Guest token data not found.")

        data = json.loads(script.string or script.get_text())
        token = data["props"]["pageProps"]["environment"]["gasToken"]

        headers = {
            "Authorization": f"Bearer {token}",
            "Connect-Region-Code": "GB",
            "Accept": "application/json",
            "Origin": "https://web.cineworld.co.uk",
            "Referer": "https://web.cineworld.co.uk/"
        }

        url = API_BASE + f"showtimes/{SHOWTIME_ID}/ticket-prices"

        print("Testing ticket-price endpoint...")
        print("Showtime ID:", SHOWTIME_ID)

        result = session.get(url, headers=headers, timeout=30)

        print("HTTP status:", result.status_code)
        print("Content type:", result.headers.get("Content-Type"))

        try:
            payload = result.json()
        except Exception:
            payload = {"raw_response": result.text}

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        record = {
            "showtime_id": SHOWTIME_ID,
            "tested_at": datetime.now(timezone.utc).isoformat(),
            "http_status": result.status_code,
            "response": payload
        }

        OUTPUT_FILE.write_text(
            json.dumps(record, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

        print("Response saved:", OUTPUT_FILE)
        print("\nAPI RESPONSE:")
        print(json.dumps(payload, indent=2, ensure_ascii=False)[:12000])

    finally:
        session.close()


if __name__ == "__main__":
    main()
