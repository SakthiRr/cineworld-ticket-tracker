import requests
from html.parser import HTMLParser


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        href = attrs.get("href", "")

        if href and ("cineworld" in href.lower() or "/api/out/" in href):
            self.links.append(href)


def test_evenitto_page():
    url = "https://evenitto.com/gb/en/movies/king?city=london"

    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("STATUS:", response.status_code)

    parser = PageParser()
    parser.feed(response.text)

    print("MATCHING LINKS:", len(parser.links))

    for link in parser.links[:10]:
        print(link)


if __name__ == "__main__":
    test_evenitto_page()