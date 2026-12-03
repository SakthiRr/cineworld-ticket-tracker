
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

PAGE_URL = (
    "https://web.cineworld.co.uk/order/showtimes/"
    "118-70727/seats?utm_source=evenitto&utm_medium=referral"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://evenitto.com/",
}

KEYWORDS = [
    "getForShowtime",
    "getForOrder",
    "getSeatLayout",
    "getByShowtime",
    "seatAvailabilities",
    "seatLayoutId",
    "availability:",
    "seating:",
]

def main():
    print("CINEWORLD SEAT API DEFINITION SCANNER")

    response = requests.get(
        PAGE_URL,
        headers=HEADERS,
        timeout=30
    )

    print("PAGE STATUS:", response.status_code)

    if response.status_code != 200:
        print("Could not retrieve the page.")
        return

    soup = BeautifulSoup(response.text, "html.parser")
    scripts = soup.find_all("script", src=True)

    print("JAVASCRIPT FILES:", len(scripts))

    found = 0

    for index, script in enumerate(scripts, 1):
        js_url = urljoin(PAGE_URL, script["src"])

        try:
            result = requests.get(
                js_url,
                headers=HEADERS,
                timeout=30
            )

            if result.status_code != 200:
                continue

            js = result.text
            matches = []

            for keyword in KEYWORDS:
                start = 0

                while True:
                    position = js.find(keyword, start)

                    if position == -1:
                        break

                    matches.append((keyword, position))
                    start = position + len(keyword)

            if not matches:
                continue

            found += 1

            print("\n" + "=" * 60)
            print(f"FILE [{index}]: {js_url.split('/')[-1]}")
            print("MATCHES:", len(matches))

            for keyword, position in matches[:12]:
                print("\nKEYWORD:", keyword)
                print(js[max(0, position - 500):
                         min(len(js), position + 900)])

        except Exception as error:
            print("DOWNLOAD ERROR:", error)

    print("\nFILES WITH MATCHES:", found)
    print("SCAN COMPLETE")

if __name__ == "__main__":
    main()
