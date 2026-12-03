import requests
import re

URL = "https://evenitto.com/gb/en/movies/king?city=london"


def test_evenitto_page():
    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    html = response.text

    print("STATUS:", response.status_code)

    # Find the screening summary
    for phrase in ["527 screenings", "283 screenings", "48 cinemas"]:
        position = html.find(phrase)

        print("\nSEARCH:", phrase)
        print("FOUND:", position)

        if position >= 0:
            print(html[max(0, position - 1500):position + 2500])

    # Inspect Next.js embedded data markers
    markers = list(re.finditer(r"__next_f", html))

    print("\nNEXT.JS MARKERS:", len(markers))

    for i, marker in enumerate(markers, 1):
        start = max(0, marker.start() - 200)
        end = min(len(html), marker.start() + 5000)

        print(f"\n--- MARKER {i} ---")
        print(html[start:end])


if __name__ == "__main__":
    test_evenitto_page()