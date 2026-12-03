import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

URL = "https://evenitto.com/gb/en/movies/king?city=london"

KEYWORDS = [
    "event-dates-day",
    "event-dates-place",
    "event-dates-more-places",
    "URLSearchParams",
    "searchParams",
    "event-dates-status",
]


def main():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0"
    })

    response = session.get(URL, timeout=30)
    print("PAGE STATUS:", response.status_code)

    soup = BeautifulSoup(response.text, "html.parser")
    scripts = soup.find_all("script", src=True)

    print("JAVASCRIPT FILES:", len(scripts))

    found = 0

    for script in scripts:
        script_url = urljoin(URL, script["src"])

        try:
            js_response = session.get(script_url, timeout=20)

            if js_response.status_code != 200:
                continue

            js = js_response.text

            for keyword in KEYWORDS:
                position = js.find(keyword)

                if position >= 0:
                    found += 1

                    start = max(0, position - 500)
                    end = min(len(js), position + 1200)

                    print("\nMATCH:", keyword)
                    print("FILE:", script_url)
                    print(js[start:end])
                    print("\n--------------------")

        except requests.RequestException:
            continue

    print("\nTOTAL MATCHES:", found)


if __name__ == "__main__":
    main()