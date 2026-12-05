import requests
from datetime import datetime, timezone

def test_cineworld_api():
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    url = (
        "https://www.cineworld.co.uk/uk/data-api-service/"
        f"v1/quickbook/10108/film-events/in-cinema/117/at-date/{date}"
    )

    try:
        response = requests.get(
            url,
            timeout=20,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        print("CINEWORLD LISTINGS API TEST")
        print("HTTP Status:", response.status_code)
        print("Response preview:", response.text[:1000])

    except requests.RequestException as error:
        print("Connection error:", error)


if __name__ == "__main__":
    test_cineworld_api()
