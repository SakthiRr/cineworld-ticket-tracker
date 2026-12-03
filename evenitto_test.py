
import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin


PAGE_URL = (
    "https://web.cineworld.co.uk/"
    "order/showtimes/118-70727/seats"
    "?utm_source=evenitto&utm_medium=referral"
)

KEYWORDS = [
    "seat",
    "showtime",
    "availability",
    "reservation",
    "layout",
    "ticket",
    "graphql",
    "api/",
    "booking"
]


def show_matches(filename, content):
    lower = content.lower()
    found = False

    for keyword in KEYWORDS:
        positions = [
            match.start()
            for match in re.finditer(
                re.escape(keyword), lower
            )
        ]

        if positions:
            if not found:
                print("\n" + "=" * 60)
                print("FILE:", filename)
                found = True

            print(
                "\nKEYWORD:",
                keyword,
                "| MATCHES:",
                len(positions)
            )

            for position in positions[:3]:
                start = max(0, position - 180)
                end = min(len(content), position + 350)

                print(
                    content[start:end]
                    .replace("\n", " ")[:550]
                )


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

    response = session.get(
        PAGE_URL,
        timeout=30
    )

    print("PAGE STATUS:", response.status_code)
    print("HTML SIZE:", len(response.text))

    if response.status_code != 200:
        print("PAGE REQUEST FAILED")
        print(response.text[:1000])
        return

    soup = BeautifulSoup(response.text, "html.parser")

    scripts = [
        urljoin(PAGE_URL, script["src"])
        for script in soup.find_all("script", src=True)
    ]

    print("JAVASCRIPT FILES FOUND:", len(scripts))

    print("\nSCANNING JAVASCRIPT FILES")

    for index, script_url in enumerate(scripts, 1):
        try:
            js = session.get(
                script_url,
                timeout=30
            )

            print(
                f"[{index}/{len(scripts)}]",
                js.status_code,
                "SIZE:",
                len(js.text),
                script_url.split("/")[-1]
            )

            if js.status_code == 200:
                show_matches(
                    script_url.split("/")[-1],
                    js.text
                )

        except requests.RequestException as error:
            print("DOWNLOAD ERROR:", error)

    print("\nJAVASCRIPT SCAN COMPLETE")


if __name__ == "__main__":
    main()
