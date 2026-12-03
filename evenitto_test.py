import requests
from bs4 import BeautifulSoup


def main():
    url = "https://evenitto.com/gb/en/movies/king"

    response = requests.get(
        url,
        params={"city": "london", "day": "2026-12-24"},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("STATUS:", response.status_code)

    soup = BeautifulSoup(response.text, "html.parser")

    print("\nSEARCHING EMBEDDED PAGE DATA")

    keywords = [
        "api/out",
        "cineworld.co.uk",
        "order/showtimes",
        "showtimes",
        "bookingUrl",
        "redirect"
    ]

    matches = 0

    for index, script in enumerate(soup.find_all("script"), 1):
        content = script.string or script.get_text()

        if not content:
            continue

        found = [
            word for word in keywords
            if word.lower() in content.lower()
        ]

        if found:
            matches += 1

            print("\n" + "=" * 60)
            print("SCRIPT:", index)
            print("MATCHES:", ", ".join(found))
            print("SCRIPT URL:", script.get("src", "INLINE SCRIPT"))

            for word in found:
                position = content.lower().find(word.lower())

                print("\nCONTEXT FOR:", word)
                print(content[max(0, position - 500):position + 1500])

    print("\nTOTAL MATCHING SCRIPTS:", matches)

    print("\nEXTERNAL JAVASCRIPT FILES")

    for script in soup.find_all("script", src=True):
        print(script.get("src"))

    print("\nINSPECTION COMPLETE")


if __name__ == "__main__":
    main()