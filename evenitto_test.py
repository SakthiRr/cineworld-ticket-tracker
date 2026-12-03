
from playwright.sync_api import sync_playwright
import json

SHOWTIME_ID = "118-70727"

URL = (
    f"https://web.cineworld.co.uk/order/showtimes/"
    f"{SHOWTIME_ID}/seats?utm_source=evenitto&utm_medium=referral"
)


def main():
    print("=" * 55)
    print("CINEWORLD SEAT DATA CAPTURE")
    print("=" * 55)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        def capture(response):
            if "digital-api.cineworld.co.uk" not in response.url:
                return

            print("\nAPI RESPONSE DETECTED")
            print("STATUS:", response.status)
            print("URL:", response.url)

            try:
                body = response.text()

                print("RESPONSE SIZE:", len(body))
                print("\nRESPONSE BODY:")

                try:
                    data = json.loads(body)
                    print(json.dumps(data, indent=2)[:20000])

                    with open("cineworld_seat_data.json", "w") as f:
                        json.dump(data, f, indent=2)

                    print("\nJSON FILE SAVED")

                except json.JSONDecodeError:
                    print(body[:5000])

            except Exception as error:
                print("CAPTURE ERROR:", error)

        page.on("response", capture)

        try:
            response = page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=90000
            )

            print("\nPAGE STATUS:",
                  response.status if response else "No response")

            page.wait_for_timeout(12000)

            print("\nFINAL URL:", page.url)
            print("PAGE TITLE:", page.title())

        except Exception as error:
            print("\nBROWSER ERROR:", error)

        finally:
            browser.close()

    print("\nCAPTURE COMPLETE")


if __name__ == "__main__":
    main()
