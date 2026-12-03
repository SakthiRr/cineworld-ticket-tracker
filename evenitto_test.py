
import requests
from html.parser import HTMLParser


URL = "https://evenitto.com/gb/en/movies/king?city=london"


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attrs = dict(attrs)
            href = attrs.get("href", "")

            if "/api/out/" in href:
                self.links.append(href)


def test_evenitto():
    print("EVENITTO LISTINGS TEST")

    try:
        response = requests.get(
            URL,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        print("HTTP STATUS:", response.status_code)

        if response.status_code != 200:
            print("Evenitto page could not be retrieved.")
            return

        parser = LinkParser()
        parser.feed(response.text)

        print("KING PAGE FOUND:", "King" in response.text)
        print("SCREENING COUNT TEXT:", "527 screenings" in response.text)
        print("BOOKING LINKS FOUND:", len(parser.links))

        for link in parser.links[:5]:
            print("LINK:", link)

    except requests.RequestException as error:
        print("ERROR:", error)


if __name__ == "__main__":
    test_evenitto()
