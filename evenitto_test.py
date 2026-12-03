import requests
from html.parser import HTMLParser


URL = "https://evenitto.com/gb/en/movies/king?city=london"


class VenueParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.venues = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attrs = dict(attrs)
            href = attrs.get("href", "")

            if "/gb/en/venues/" in href:
                self.venues.add(href)


def test_evenitto_page():
    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("STATUS:", response.status_code)

    parser = VenueParser()
    parser.feed(response.text)

    print("LONDON VENUE LINKS:", len(parser.venues))

    for venue in sorted(parser.venues):
        print("https://evenitto.com" + venue)


if __name__ == "__main__":
    test_evenitto_page()