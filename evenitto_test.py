
import requests

def main():
    urls = [
        "https://evenitto.com/api/gb/en/cities",
        "https://evenitto.com/api/gb/en/cities?market=gb&locale=en"
    ]

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json"
    }

    for url in urls:
        print("\n" + "=" * 50)
        print("TESTING:", url)

        try:
            response = requests.get(
                url,
                headers=headers,
                timeout=30
            )

            print("STATUS:", response.status_code)
            print("CONTENT TYPE:", response.headers.get("content-type"))
            print("RESPONSE:")
            print(response.text[:10000])

        except Exception as error:
            print("ERROR:", error)

    print("\nCITY API TEST COMPLETE")


if __name__ == "__main__":
    main()
