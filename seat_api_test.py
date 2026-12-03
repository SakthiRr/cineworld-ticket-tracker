
import json
from bs4 import BeautifulSoup
from curl_cffi import requests

HOME_URL = "https://web.cineworld.co.uk/"
API_URL = (
    "https://digital-api.cineworld.co.uk/ocapi/v1/"
    "showtimes/118-70727/seat-availability"
)

def main():
    session = requests.Session(impersonate="chrome")

    print("CINEWORLD SEAT API AUTHENTICATION TEST")
    print("=" * 45)

    # Step 1: Obtain a fresh guest token
    print("STEP 1: Fetching Cineworld homepage...")

    home = session.get(HOME_URL, timeout=30)
    print("Homepage HTTP status:", home.status_code)

    if home.status_code not in (200, 404):
        print("STOP: Homepage did not return an accepted status.")
        return

    soup = BeautifulSoup(home.text, "html.parser")
    script = soup.select_one("script#__NEXT_DATA__")

    if not script:
        print("STOP: Next.js page data not found.")
        return

    try:
        data = json.loads(script.string or script.get_text())
        token = data["props"]["pageProps"]["environment"]["gasToken"]
    except (ValueError, KeyError, TypeError):
        print("STOP: Guest token could not be extracted.")
        return

    if not token:
        print("STOP: Guest token is empty.")
        return

    print("Guest token obtained. Value hidden.")
    print("Token length:", len(token))

    # Step 2: Call the seat availability endpoint
    print("\nSTEP 2: Requesting seat availability...")

    headers = {
        "Authorization": f"Bearer {token}",
        "Connect-Region-Code": "GB",
        "Accept": "application/json",
        "Origin": "https://web.cineworld.co.uk",
        "Referer": "https://web.cineworld.co.uk/",
    }

    try:
        response = session.get(
            API_URL,
            headers=headers,
            timeout=30,
        )
    except Exception as error:
        print("REQUEST ERROR:", type(error).__name__)
        return

    print("Seat API HTTP status:", response.status_code)
    print("Content type:", response.headers.get("content-type", "unknown"))

    # Step 3: Report the result without exposing credentials
    if response.status_code == 200:
        try:
            result = response.json()
            print("JSON response: YES")
            print("Top-level keys:", list(result.keys()))

            print("\nRESULT: AUTHENTICATED REQUEST SUCCEEDED")
            print("Now inspect the response structure for seat data.")

        except ValueError:
            print("HTTP 200, but response was not valid JSON.")

    elif response.status_code == 401:
        print("RESULT: AUTHENTICATION REJECTED")

    elif response.status_code == 403:
        print("RESULT: REQUEST BLOCKED")

    else:
        print("RESULT: UNEXPECTED HTTP STATUS")

if __name__ == "__main__":
    main()
