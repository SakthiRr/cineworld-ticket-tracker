
from playwright.sync_api import sync_playwright
import json

SHOWTIME_ID = "118-70727"

SEAT_URL = (
    f"https://web.cineworld.co.uk/order/showtimes/"
    f"{SHOWTIME_ID}/seats?utm_source=evenitto&utm_medium=referral"
)


def main():
    print("CINEWORLD API RESPONSE INVESTIGATION")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        def capture_response(response):
            if "seat-availability" in response.url:
                print("\n" + "=" * 55)
                print("SEAT AVAILABILITY API FOUND")
                print("STATUS:", response.status)
                print("URL:", response.url)

                try:
                    data = response.json()
                    print("\nAPI JSON RESPONSE:")
                    print(json.dumps(data, indent=2)[:15000])
                except Exception as error:
                    print("JSON ERROR:", error)
                    try:
                        print(response.text()[:5000])
                    except Exception:
                        print("Could not read response body.")

                print("=" * 55)

        page.on("response", capture_response)

        try:
            page.goto(
                SEAT_URL,
                wait_until="domcontentloaded",
                timeout=90000
            )

            page.wait_for_timeout(15000)

            print("\nFINAL PAGE:", page.url)

        except Exception as error:
            print("BROWSER ERROR:", error)

        finally:
            browser.close()

    print("\nINVESTIGATION COMPLETE")


if __name__ == "__main__":
    main()
