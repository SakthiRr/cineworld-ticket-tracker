
from playwright.sync_api import sync_playwright
import json

SHOWTIME_ID = "118-70727"

SEAT_URL = (
    "https://web.cineworld.co.uk/order/showtimes/"
    + SHOWTIME_ID
    + "/seats?utm_source=evenitto&utm_medium=referral"
)


def main():
    print("=" * 55)
    print("CINEWORLD PLAYWRIGHT BROWSER TEST")
    print("=" * 55)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        page = browser.new_page(
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        )

        page.on(
            "response",
            lambda response: print(
                "API RESPONSE:",
                response.status,
                response.url[:180]
            )
            if "seat-availability" in response.url
            else None
        )

        try:
            print("\nOPENING SEAT PAGE:")
            print(SEAT_URL)

            response = page.goto(
                SEAT_URL,
                wait_until="domcontentloaded",
                timeout=90000
            )

            print("\nPAGE STATUS:", response.status if response else "No response")

            page.wait_for_timeout(15000)

            print("FINAL URL:", page.url)
            print("PAGE TITLE:", page.title())

            text = page.locator("body").inner_text(timeout=15000)

            print("\nPAGE TEXT PREVIEW:")
            print(text[:5000])

            print("\nSEAT ELEMENT CHECK:")

            selectors = [
                ".v-seat-picker-seat",
                "[class*='seat-picker-seat']",
                "[data-seat-id]",
                "[data-testid*='seat']"
            ]

            for selector in selectors:
                count = page.locator(selector).count()
                print(selector, "=", count)

            print("\nSCREENSHOT:")
            page.screenshot(
                path="cineworld_browser_test.png",
                full_page=True
            )
            print("Screenshot saved.")

        except Exception as error:
            print("\nBROWSER ERROR:", str(error))

        finally:
            browser.close()

    print("\nTEST COMPLETE")


if __name__ == "__main__":
    main()
