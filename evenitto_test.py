import requests
from html.parser import HTMLParser

URL = "https://evenitto.com/gb/en/venues/cineworld-london-ilford"


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.current_link = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attrs = dict(attrs)
            self.current_link = {
                "url": attrs.get("href", ""),
                "text": ""
            }

    def handle_data(self, data):
        if self.current_link:
            self.current_link["text"] += data.strip() + " "

    def handle_endtag(self, tag):
        if tag == "a" and self.current_link:
            self.links.append(self.current_link)
            self.current_link = None


def test_evenitto_page():
    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("STATUS:", response.status_code)
    print("PAGE SIZE:", len(response.text))

    parser = LinkParser()
    parser.feed(response.text)

    print("\nRELEVANT LINKS:")

    for link in parser.links:
        text = link["text"].strip()
        url = link["url"]

        if any(word in (text + url).lower()
               for word in ["king", "book", "ticket", "screening", "show"]):
            print(text, "->", url)


if __name__ == "__main__":
    test_evenitto_page()