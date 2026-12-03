
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://evenitto.com"

def main():
    response = requests.get(
        BASE + "/gb/en/movies/king",
        params={"city": "london", "day": "2026-12-24"},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    soup = BeautifulSoup(response.text, "html.parser")

    keywords = [
        "/api/out/",
        "api/out",
        "ticketHref",
        "eps-slot",
        "noopener",
        "nofollow"
    ]

    print("PAGE STATUS:", response.status_code)

    for script in soup.find_all("script", src=True):
        script_url = urljoin(BASE, script["src"])

        try:
            js = requests.get(
                script_url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=30
            ).text

            found = []

            for keyword in keywords:
                if keyword.lower() in js.lower():
                    found.append(keyword)

            if not found:
                continue

            print("\n" + "=" * 60)
            print("FILE:", script_url)
            print("MATCHES:", found)

            for keyword in found:
                start = 0
                count = 0

                while count < 3:
                    pos = js.lower().find(keyword.lower(), start)

                    if pos == -1:
                        break

                    print("\nKEYWORD:", keyword)
                    print(js[max(0, pos-700):pos+1800])

                    start = pos + len(keyword)
                    count += 1

        except Exception as error:
            print("ERROR:", error)

    print("\nSEARCH COMPLETE")


if __name__ == "__main__":
    main()
