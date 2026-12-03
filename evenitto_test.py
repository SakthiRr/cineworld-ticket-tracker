import requests
import re

url = "https://evenitto.com/gb/en/movies/king?city=london"

response = requests.get(
    url,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30
)

html = response.text

print("STATUS:", response.status_code)
print("PAGE SIZE:", len(html))

for word in ["King", "screenings", "cinema", "venue", "showtime", "__NEXT_DATA__", "__NUXT__"]:
    print(word, ":", html.lower().count(word.lower()))

print("\nJAVASCRIPT FILES:")

scripts = re.findall(
    r'<script[^>]+src=["\']([^"\']+)',
    html,
    re.IGNORECASE
)

print("SCRIPT COUNT:", len(scripts))

for script in scripts[:15]:
    print(script)
def test_evenitto_page():