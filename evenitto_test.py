
import requests

URL = (
    "https://web.cineworld.co.uk/"
    "order/showtimes/118-70727/seats"
    "?utm_source=evenitto&utm_medium=referral"
)

def main():
    session = requests.Session()

    response = session.get(
        URL,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": (
                "text/html,application/xhtml+xml,"
                "application/xml;q=0.9,*/*;q=0.8"
            ),
            "Accept-Language": "en-GB,en;q=0.9",
            "Referer": "https://evenitto.com/"
        },
        timeout=30
    )

    print("STATUS:", response.status_code)
    print("FINAL URL:", response.url)
    print("SERVER:", response.headers.get("Server"))
    print("CONTENT TYPE:", response.headers.get("Content-Type"))
    print("HTML SIZE:", len(response.text))

    print("\nIMPORTANT RESPONSE HEADERS:")

    for key, value in response.headers.items():
        if key.lower() in [
            "cf-ray",
            "retry-after",
            "server",
            "content-type",
            "location"
        ]:
            print(key, ":", value)

    print("\nRESPONSE PREVIEW:")
    print(response.text[:1500])

    print("\nDIAGNOSTIC COMPLETE")


if __name__ == "__main__":
    main()
