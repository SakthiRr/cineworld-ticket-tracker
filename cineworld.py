import requests

def test_cineworld_connection():
    url = "https://www.cineworld.co.uk"

    try:
        response = requests.get(
            url,
            timeout=20,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        print("CINEWORLD CONNECTION TEST")
        print("HTTP Status:", response.status_code)
        print("Final URL:", response.url)
        print("Response preview:", response.text[:500])

        if response.status_code == 200:
            print("Website connection successful!")
        else:
            print("Website responded, but access may be restricted.")

    except requests.RequestException as error:
        print("Connection error:", error)


if __name__ == "__main__":
    test_cineworld_connection()
