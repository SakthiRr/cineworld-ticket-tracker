
import json
import time
from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"
TARGET_DATE = "2026-12-24"

def main():
    session = requests.Session(impersonate="chrome")

    print("CINEWORLD UK SHOWTIME DISCOVERY")
    print("DATE:", TARGET_DATE)
    print("=" * 45)

    # Obtain a fresh guest token
    home = session.get(HOME_URL, timeout=30)

    if home.status_code not in (200, 404):
        print("Homepage failed:", home.status_code)
        return

    soup = BeautifulSoup(home.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        print("Guest token page data not found.")
        return

    try:
        data = json.loads(script.string or script.get_text())
        token = data["props"]["pageProps"]["environment"]["gasToken"]
    except (ValueError, KeyError, TypeError):
        print("Could not extract guest token.")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/",
    }

    # Get the Cineworld cinema list
    print("\nFetching Cineworld cinema list...")

    response = session.get(
        API_BASE + "sites",
        headers=headers,
        timeout=30
    )

    print("Cinema list HTTP status:", response.status_code)

    if response.status_code != 200:
        print("Could not retrieve cinema list.")
        return

    sites = response.json().get("sites", [])
    print("Total cinemas returned:", len(sites))

    king_shows = []
    checked = 0
    failed = 0

    # Check each cinema for the selected date
    for site in sites:
        site_id = str(site.get("id", "")).zfill(3)
        cinema_name = site.get("name", {}).get("text", "Unknown")

        if not site_id.strip("0"):
            continue

        url = API_BASE + f"showtimes/by-business-date/{TARGET_DATE}"

        try:
            result = session.get(
                url,
                params={"siteIds": site_id},
                headers=headers,
                timeout=30
            )

            if result.status_code != 200:
                failed += 1
                continue

            payload = result.json()
            related = payload.get("relatedData", {})
            films = related.get("films", [])

            film_names = {
                film.get("id"): film.get("title", {}).get("text", "")
                for film in films
            }

            for show in payload.get("showtimes", []):
                film_name = film_names.get(show.get("filmId"), "")

                if "king" not in film_name.lower():
                    continue

                king_shows.append({
                    "cinema": cinema_name,
                    "cinema_id": site_id,
                    "film": film_name,
                    "showtime_id": show.get("id"),
                    "starts_at": show.get("schedule", {}).get("startsAt"),
                    "booking_url": (
                        "https://web.cineworld.co.uk/order/showtimes/"
                        + str(show.get("id")) + "/seats"
                    )
                })

            checked += 1

        except Exception:
            failed += 1

        time.sleep(0.2)

    print("\nDISCOVERY RESULTS")
    print("=" * 45)
    print("Cinemas checked:", checked)
    print("Failed cinema requests:", failed)
    print("King screenings found:", len(king_shows))

    for show in king_shows:
        print("\n" + json.dumps(show, indent=2))

    print("\nRESULT: SHOWTIME DISCOVERY TEST COMPLETE")

if __name__ == "__main__":
    main()
