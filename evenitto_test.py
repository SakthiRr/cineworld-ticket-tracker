import requests


def test_booking_link():
    url = "https://evenitto.com/api/out/oAlNjuRsoMdLbX6eXIAwNehM3laeCgddlPMQp1NLwRZBMKnKq83wILxEpicj0mF88jb5Lmy93-T8vqh2Ik5aHYPpOXny_ZBG0uos"

    try:
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0"},
            allow_redirects=False
        )

        print("EVENITTO BOOKING LINK TEST")
        print("HTTP STATUS:", response.status_code)
        print("REDIRECT LOCATION:", response.headers.get("Location"))
        print("CONTENT TYPE:", response.headers.get("Content-Type"))
        print("RESPONSE:", response.text[:500])

    except requests.RequestException as error:
        print("ERROR:", error)


if __name__ == "__main__":
    test_booking_link()