
import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin


PAGE_URL = (
    "https://web.cineworld.co.uk/"
    "order/showtimes/118-70727/seats"
    "?utm_source=evenitto&utm_medium=referral"
)

TERMS = [
    "showtimeSeatAvailability",
    "seatLayout",
    "seatMap",
    "seatAvailabilities",
    "showtimeId"
]


def main():
    session = requests.Session()

    session.headers.update({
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
    })

    page = session.get(PAGE_URL, timeout=30)

    print("PAGE STATUS:", page.status_code)

    if page.status_code != 200:
        print("Could not retrieve the page.")
        return

    soup = BeautifulSoup(page.text, "html.parser")

    scripts = [
        urljoin(PAGE_URL, item["src"])
        for item in soup.find_all("script", src=True)
    ]

    print("JAVASCRIPT FILES:", len(scripts))

    for script_url in scripts:
        filename = script_url.split("/")[-1]

        try:
            response = session.get(script_url, timeout=30)

            if response.status_code != 200:
                continue

            content = response.text
            matches_found = False

            for term in TERMS:
                positions = [
                    match.start()
                    for match in re.finditer(
                        re.escape(term),
                        content,
                        re.IGNORECASE
                    )
                ]

                if positions:
                    if not matches_found:
                        print("\n" + "=" * 65)
                        print("FILE:", filename)
                        matches_found = True

                    print(
                        "\nTERM:", term,
                        "| TOTAL MATCHES:", len(positions)
                    )

                    for position in positions[:5]:
                        start = max(0, position - 700)
                        end = min(len(content), position + 1100)

                        print("\n--- CONTEXT ---")
                        print(content[start:end])

            # Find possible API paths containing seat/showtime.
            paths = re.findall(
                r'["\']([^"\']{1,200})["\']',
                content
            )

            relevant_paths = sorted(set(
                path for path in paths
                if (
                    "seat" in path.lower()
                    or "showtime" in path.lower()
                )
                and (
                    "/" in path
                    or "?" in path
                )
            ))

            if relevant_paths:
                print("\nPOSSIBLE API PATHS IN:", filename)

                for path in relevant_paths[:30]:
                    print(path)

        except requests.RequestException as error:
            print("DOWNLOAD ERROR:", filename, error)

    print("\nTARGETED SCAN COMPLETE")


if __name__ == "__main__":
    main()
