
import re
import requests


def main():
    url = "https://evenitto.com/_next/static/chunks/2_0_j98myoyny.js"

    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    print("STATUS:", response.status_code)

    if response.status_code != 200:
        print("Could not download the JavaScript file.")
        return

    content = response.text
    marker = '16380,a=>{a.s(["f",0,['

    position = content.find(marker)

    if position == -1:
        print("City list marker not found.")
        return

    start = position + len(marker)
    end = content.find("])", start)

    if end == -1:
        print("Could not locate the end of the city list.")
        return

    city_data = content[start:end]
    cities = re.findall(r'"([^"]+)"', city_data)

    print("\nTOTAL CITY SLUGS:", len(cities))
    print("\nCOMPLETE CITY LIST:")

    for city in cities:
        print(city)

    print("\nEXTRACTION COMPLETE")


if __name__ == "__main__":
    main()
