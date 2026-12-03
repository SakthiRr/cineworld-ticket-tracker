
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

SEAT_PAGE = (
    "https://web.cineworld.co.uk/order/showtimes/"
    "118-70727/seats?utm_source=evenitto&utm_medium=referral"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://evenitto.com/",
    "Accept": "text/html,application/xhtml+xml,*/*",
}


def main():
    print("=" * 55)
    print("CINEWORLD SEAT API MODULE INVESTIGATION")
    print("SHOWTIME: 118-70727")
    print("=" * 55)

    session = requests.Session()
    session.headers.update(HEADERS)

    try:
        response = session.get(SEAT_PAGE, timeout=30)
        print("PAGE STATUS:", response.status_code)
        print("PAGE SIZE:", len(response.text))

        if response.status_code != 200:
            print("PAGE BLOCKED OR UNAVAILABLE.")
            print("STOPPING WITHOUT GUESSING AN API URL.")
            return

        soup = BeautifulSoup(response.text, "html.parser")
        scripts = []

        for tag in soup.find_all("script", src=True):
            src = urljoin(SEAT_PAGE, tag["src"])
            if ".js" in src and src not in scripts:
                scripts.append(src)

        print("JAVASCRIPT FILES FOUND:", len(scripts))

        if not scripts:
            print("No JavaScript files found.")
            return

        total_downloaded = 0
        module_hits = 0
        api_hits = 0

        for index, script_url in enumerate(scripts, 1):
            try:
                js_response = session.get(
                    script_url,
                    timeout=25
                )

                if js_response.status_code != 200:
                    print(
                        f"[{index}/{len(scripts)}] "
                        f"HTTP {js_response.status_code}"
                    )
                    continue

                source = js_response.text
                total_downloaded += 1
                filename = script_url.split("/")[-1].split("?")[0]

                # Find references and possible definitions
                # of module 113180.
                matches = list(
                    re.finditer(r"113180", source)
                )

                if matches:
                    module_hits += 1
                    print("\n" + "=" * 55)
                    print("MODULE 113180 FOUND IN:", filename)
                    print("MATCH COUNT:", len(matches))

                    for match in matches[:8]:
                        start = max(0, match.start() - 700)
                        end = min(len(source), match.end() + 1200)
                        print("\n--- MODULE CONTEXT ---")
                        print(source[start:end])

                # Search for actual API method definitions
                # or route strings.
                terms = [
                    "getForShowtime",
                    "getForOrder",
                    "seating/availability",
                    "seating.availability",
                ]

                for term in terms:
                    position = 0

                    while True:
                        position = source.find(term, position)
                        if position == -1:
                            break

                        api_hits += 1
                        start = max(0, position - 600)
                        end = min(len(source), position + 1200)

                        print("\n--- API MATCH ---")
                        print("FILE:", filename)
                        print("TERM:", term)
                        print(source[start:end])

                        position += len(term)

            except requests.RequestException as error:
                print("DOWNLOAD ERROR:", script_url)
                print(str(error))

        print("\n" + "=" * 55)
        print("INVESTIGATION SUMMARY")
        print("JS FILES FOUND:", len(scripts))
        print("JS FILES DOWNLOADED:", total_downloaded)
        print("FILES WITH MODULE 113180:", module_hits)
        print("API METHOD MATCHES:", api_hits)
        print("INVESTIGATION COMPLETE")
        print("=" * 55)


if __name__ == "__main__":
    main()
