
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

def main():
    page_url = "https://evenitto.com/gb/en/movies/king?city=london"

    headers = {"User-Agent": "Mozilla/5.0"}

    response = requests.get(page_url, headers=headers, timeout=30)
    soup = BeautifulSoup(response.text, "html.parser")

    scripts = soup.find_all("script", src=True)

    terms = [
        "event-dates-more-places",
        "event-dates-place",
        "more-places",
        "showAllCities",
        "cities"
    ]

    print("SEARCHING EVENITTO JAVASCRIPT")
    print("FILES FOUND:", len(scripts))

    for script in scripts:
        js_url = urljoin(page_url, script["src"])

        try:
            js_response = requests.get(
                js_url,
                headers=headers,
                timeout=30
            )

            if js_response.status_code != 200:
                continue

            content = js_response.text
            matches = []

            for term in terms:
                start = 0

                while True:
                    position = content.find(term, start)

                    if position == -1:
                        break

                    matches.append((position, term))
                    start = position + len(term)

            if matches:
                print("\n" + "=" * 60)
                print("FILE:", js_url)

                shown = set()

                for position, term in matches:
                    start = max(0, position - 700)
                    end = min(len(content), position + 1500)
                    snippet = content[start:end]

                    if snippet not in shown:
                        print("\nMATCH:", term)
                        print(snippet)
                        shown.add(snippet)

                    if len(shown) >= 5:
                        break

        except Exception as error:
            print("FILE ERROR:", js_url, error)

    print("\nJAVASCRIPT SEARCH COMPLETE")


if __name__ == "__main__":
    main()
