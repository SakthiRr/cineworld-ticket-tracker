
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

    slots = soup.select('[data-cy="event-dates-slot"]')

    print("SHOWTIME ELEMENTS:", len(slots))

    for index, slot in enumerate(slots[:5], 1):
        print("\n" + "=" * 50)
        print("SHOWTIME:", index)
        print("TEXT:", slot.get_text(" ", strip=True))
        print("TAG:", slot.name)
        print("ATTRIBUTES:", slot.attrs)

        if slot.name == "a":
            print("DIRECT LINK:", slot.get("href"))

        parent = slot.parent

        for level in range(1, 4):
            if not parent:
                break

            print(f"\nPARENT LEVEL {level}:")
            print("TAG:", parent.name)
            print("ATTRIBUTES:", parent.attrs)

            links = parent.find_all("a", href=True)

            for link in links[:5]:
                print(
                    "LINK:",
                    link.get_text(" ", strip=True),
                    "=>",
                    link.get("href")
                )

            parent = parent.parent

    print("\nDIAGNOSTIC COMPLETE")


if __name__ == "__main__":
    main()
