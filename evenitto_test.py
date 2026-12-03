
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

def main():
    url = "https://evenitto.com/gb/en/movies/king?city=london"

    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    soup = BeautifulSoup(response.text, "html.parser")

    print("EVENITTO JAVASCRIPT INSPECTION")
    print("STATUS:", response.status_code)

    scripts = soup.find_all("script", src=True)

    print("\nTOTAL JAVASCRIPT FILES:", len(scripts))

    for script in scripts:
        script_url = urljoin(url, script["src"])
        print(script_url)

    print("\n--- INLINE CITY DATA ---")

    for script in soup.find_all("script"):
        content = script.string or script.get_text()

        if content and any(term in content.lower() for term in [
            "event-dates-more-places",
            "event-dates-place",
            "cities",
            "places"
        ]):
            print(content[:5000])
            print("\n--------------------")

    print("\nINSPECTION COMPLETE")


if __name__ == "__main__":
    main()
