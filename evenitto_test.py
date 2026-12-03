
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

URL = (
    "https://web.cineworld.co.uk/order/showtimes/"
    "118-70727/seats?utm_source=evenitto&utm_medium=referral"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://evenitto.com/",
}

def main():
    print("CINEWORLD API CLIENT MODULE SEARCH")

    r = requests.get(URL, headers=HEADERS, timeout=30)
    print("PAGE STATUS:", r.status_code)

    if r.status_code != 200:
        print("Page blocked. No further requests.")
        return

    soup = BeautifulSoup(r.text, "html.parser")

    scripts = soup.find_all("script", src=True)
    print("SCRIPTS:", len(scripts))

    for script in scripts:
        js_url = urljoin(URL, script["src"])

        if "18icc96pm277f.js" not in js_url:
            continue

        js = requests.get(
            js_url, headers=HEADERS, timeout=30
        )

        print("API CLIENT STATUS:", js.status_code)

        if js.status_code != 200:
            return

        source = js.text

        for term in [
            "getForShowtime",
            "getForOrder",
            "seating",
            "availability",
        ]:
            print("\nTERM:", term)
            position = source.find(term)
            print("FOUND:", position)

            if position >= 0:
                print(source[max(0, position-1000):
                             position+1800])

    print("\nSEARCH COMPLETE")

if __name__ == "__main__":
    main()
