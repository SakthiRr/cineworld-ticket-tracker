import requests
import re

url = "https://evenitto.com/gb/en/movies/king?city=london"

response = requests.get(
    url,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30
)

print("STATUS:", response.status_code)

patterns = [
    r"https?[^\"'\s<>]*cineworld[^\"'\s<>]*",
    r"/order/showtimes/[^\"'\s<>]*",
    r"sessionId.{0,100}",
    r"cinemaId.{0,100}"
]

for pattern in patterns:
    matches = re.findall(pattern, response.text, re.IGNORECASE)
    print("\nPATTERN:", pattern)
    print("MATCHES:", len(matches))

    for match in matches[:10]:
        print(match)
def test_evenitto_page():
    pass