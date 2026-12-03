
import requests
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin


URL = (
    "https://web.cineworld.co.uk/"
    "order/showtimes/118-70727/seats"
    "?utm_source=evenitto&utm_medium=referral"
)


def main():
    response = requests.get(
        URL,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        },
        timeout=30
    )

    print("STATUS:", response.status_code)
    print("HTML SIZE:", len(response.text))

    soup = BeautifulSoup(response.text, "html.parser")

    print("\nJAVASCRIPT FILES:")

    scripts = soup.find_all("script", src=True)

    for script in scripts:
        print(urljoin(URL, script["src"]))

    print("\nEMBEDDED DATA SCRIPTS:")

    for script in soup.find_all("script"):
        script_id = script.get("id", "")
        script_text = script.string or script.get_text()

        if script_id or script_text.strip():
            print(
                "ID:", script_id,
                "| TYPE:", script.get("type", ""),
                "| LENGTH:", len(script_text)
            )

            if script_id == "__NEXT_DATA__":
                print("NEXT DATA PREVIEW:")
                print(script_text[:2000])

    print("\nKEYWORD COUNTS IN HTML:")

    keywords = [
        "seat",
        "seat-picker",
        "showtime",
        "showId",
        "sessionId",
        "availability",
        "api/",
        "__NEXT_DATA__",
        "pageProps",
        "prerenderReady"
    ]

    html_lower = response.text.lower()

    for keyword in keywords:
        print(keyword, ":", html_lower.count(keyword.lower()))

    print("\nHTML MATCHING CONTEXT:")

    for keyword in ["seat", "showtime", "api/"]:
        matches = list(
            re.finditer(re.escape(keyword), html_lower)
        )

        for match in matches[:3]:
            start = max(0, match.start() - 200)
            end = min(len(response.text), match.end() + 400)

            print("\n---", keyword, "---")
            print(response.text[start:end])

    print("\nDIAGNOSTIC COMPLETE")


if __name__ == "__main__":
    main()
