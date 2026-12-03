
import re
import requests
from urllib.parse import urljoin

BASE = "https://web.cineworld.co.uk"
BUILD_ID = "imfeBZLzfQtkc87cysTy-"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://evenitto.com/",
}

KEYWORDS = [
    "getForShowtime",
    "getForOrder",
    "getSeatLayout",
    "seatAvailabilities",
    "seatLayoutId",
]

def main():
    print("CINEWORLD API DEFINITION SEARCH")
    print("BUILD ID:", BUILD_ID)

    session = requests.Session()
    session.headers.update(HEADERS)

    manifest_url = (
        f"{BASE}/_next/static/{BUILD_ID}/_buildManifest.js"
    )

    print("\nDOWNLOADING BUILD MANIFEST")

    response = session.get(manifest_url, timeout=30)
    print("MANIFEST STATUS:", response.status_code)

    if response.status_code != 200:
        print("Manifest unavailable. Stopping safely.")
        return

    manifest = response.text

    files = set(re.findall(
        r'["\']([^"\']+\.js)["\']',
        manifest
    ))

    # Previously discovered important JavaScript files
    files.update([
        "static/chunks/18icc96pm277f.js",
        "static/chunks/1gv1mtq5arg68.js",
        "static/chunks/2esw5eztyp7ew.js",
    ])

    print("JAVASCRIPT FILES FOUND:", len(files))

    matched_files = 0

    for index, filename in enumerate(sorted(files), 1):
        if filename.startswith("http"):
            js_url = filename
        else:
            js_url = urljoin(
                BASE + "/_next/",
                filename.lstrip("/")
            )

        try:
            result = session.get(js_url, timeout=30)

            if result.status_code != 200:
                continue

            js = result.text
            matches = []

            for keyword in KEYWORDS:
                start = 0

                while True:
                    position = js.find(keyword, start)

                    if position == -1:
                        break

                    matches.append((keyword, position))
                    start = position + len(keyword)

            if not matches:
                continue

            matched_files += 1

            print("\n" + "=" * 65)
            print("FILE:", filename)
            print("MATCHES:", len(matches))

            for keyword, position in matches[:10]:
                print("\nKEYWORD:", keyword)
                print(
                    js[max(0, position - 700):
                       min(len(js), position + 1200)]
                )

        except Exception as error:
            print("DOWNLOAD ERROR:", filename, error)

    print("\nFILES WITH MATCHES:", matched_files)
    print("SEARCH COMPLETE")

if __name__ == "__main__":
    main()
