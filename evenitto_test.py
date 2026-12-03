
import requests
import json

SHOWTIME_ID = "118-70727"

API_URL = (
    "https://cms-api-web.cineworld.co.uk"
    "/api/v1/sales-channels/Web/showtimes/"
    + SHOWTIME_ID
    + "/seat-availability"
)

headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    "Origin": "https://web.cineworld.co.uk",
    "Referer": "https://web.cineworld.co.uk/",
}

def main():
    print("CINEWORLD DIRECT SEAT AVAILABILITY TEST")
    print("SHOWTIME:", SHOWTIME_ID)
    print("API URL:", API_URL)

    try:
        response = requests.get(
            API_URL,
            headers=headers,
            timeout=30
        )

        print("\nHTTP STATUS:", response.status_code)
        print("CONTENT TYPE:", response.headers.get("Content-Type"))
        print("RESPONSE SIZE:", len(response.content))
        print("\nRESPONSE PREVIEW:")

        try:
            data = response.json()
            print(json.dumps(data, indent=2)[:12000])
        except ValueError:
            print(response.text[:5000])

    except requests.RequestException as error:
        print("REQUEST ERROR:", error)

    print("\nTEST COMPLETE")

if __name__ == "__main__":
    main()
