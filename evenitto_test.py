
import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin


PAGE_URL = (
    "https://web.cineworld.co.uk/"
    "order/showtimes/118-70727/seats"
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

                print(content[start:end].replace("\n", " ")[:550])


def main():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0"
    })

    response = session.get(
        PAGE_URL,
        timeout=30
    )

    print("PAGE STATUS:", response.status_code)

    soup = BeautifulSoup(response.text, "html.parser")

    scripts = [
        urljoin(PAGE_URL, script["src"])
        for script in soup.find_all("script", src=True)
    ]

    print("JAVASCRIPT FILES FOUND:", len(scripts))

    build_match = re.search(
        r'"buildId":"([^"]+)"',
        response.text
    )

    if build_match:
        build_id = build_match.group(1)

        manifest_url = (
            "https://web.cineworld.co.uk/"
            f"_next/static/{build_id}/_buildManifest.js"
        )

        print("\nCHECKING BUILD MANIFEST")

        manifest = session.get(
            manifest_url,
            timeout=30
        )

        print("MANIFEST STATUS:", manifest.status_code)

        if manifest.status_code == 200:
            show_matches(
                "BUILD MANIFEST",
                manifest.text
            )

    print("\nSCANNING JAVASCRIPT FILES")

    for index, script_url in enumerate(scripts, 1):
        try:
            js = session.get(
                script_url,
                timeout=30
            )

            print(
                f"\n[{index}/{len(scripts)}]",
                js.status_code,
                "SIZE:",
                len(js.text)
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
