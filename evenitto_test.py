
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

SEAT_PAGE = (
    "https://web.cineworld.co.uk/order/showtimes/"
    "118-70727/seats?utm_source=evenitto&utm_medium=referral"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://evenitto.com/",
}


def main():
    print("CINEWORLD SEAT API INVESTIGATION")

    session = requests.Session()
    session.headers.update(HEADERS)

    try:
        response = session.get(SEAT_PAGE, timeout=30)
        print("PAGE STATUS:", response.status_code)
        print("PAGE SIZE:", len(response.text))

        if response.status_code != 200:
            print("PAGE BLOCKED. STOPPING.")
            return

        soup = BeautifulSoup(response.text, "html.parser")
        scripts = []

        for tag in soup.find_all("script", src=True):
            url = urljoin(SEAT_PAGE, tag["src"])
            if ".js" in url and url not in scripts:
                scripts.append(url)

        print("JAVASCRIPT FILES:", len(scripts))

        downloaded = 0
        module_hits = 0
        api_hits = 0

        for index, url in enumerate(scripts, 1):
            try:
                result = session.get(url, timeout=25)

                if result.status_code != 200:
                    print(f"[{index}] HTTP {result.status_code}")
                    continue

                downloaded += 1
                source = result.text
                filename = url.split("/")[-1].split("?")[0]

                matches = list(re.finditer("113180", source))

                if matches:
                    module_hits += 1
                    print("\nMODULE 113180 FOUND:", filename)

                    for match in matches[:8]:
                        start = max(0, match.start() - 700)
                        end = min(len(source), match.end() + 1200)
                        print("\n--- MODULE CONTEXT ---")
                        print(source[start:end])

                for term in [
                    "getForShowtime",
                    "getForOrder",
                    "seating/availability",
                    "seating.availability",
                ]:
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
                print("DOWNLOAD ERROR:", str(error))

        print("\n===== SUMMARY =====")
        print("FILES FOUND:", len(scripts))
        print("FILES DOWNLOADED:", downloaded)
        print("MODULE HITS:", module_hits)
        print("API MATCHES:", api_hits)
        print("INVESTIGATION COMPLETE")

    except requests.RequestException as error:
        print("PAGE REQUEST ERROR:", str(error))


if __name__ == "__main__":
    main()
