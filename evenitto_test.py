
from playwright.sync_api import sync_playwright

SHOWTIME_ID = "118-70727"

URL = (
    f"https://web.cineworld.co.uk/order/showtimes/"
    f"{SHOWTIME_ID}/seats?utm_source=evenitto&utm_medium=referral"
)


def main():
    print("CINEWORLD BROWSER NETWORK DIAGNOSTIC")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        def log_request(request):
            if "api" in request.url.lower():
                print("\nREQUEST:", request.method, request.url[:300])

        def log_response(response):
            if "api" in response.url.lower():
                print("RESPONSE:", response.status, response.url[:300])

        page.on("request", log_request)
        page.on("response", log_response)

        try:
            response = page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=90000
            )

            print("\nPAGE STATUS:", response.status if response else "None")

            page.wait_for_timeout(20000)

            print("\nFINAL URL:", page.url)
            print("PAGE TITLE:", page.title())

            print("\nPAGE TEXT:")
            print(page.locator("body").inner_text()[:4000])

        except Exception as error:
            print("ERROR:", error)

        finally:
            browser.close()

    print("\nDIAGNOSTIC COMPLETE")


if __name__ == "__main__":
    main()
