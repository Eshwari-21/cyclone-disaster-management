import requests

url = "https://apwrims.ap.gov.in/main.18bb1a03d9f06397.js"
js = requests.get(url).text

keys = [
    "MIS_GROUNDWATER_LEVELS_TABLE",
    "MIS_GW_LEVELS_TABLE",
    "MIS_GROUNDWATER_LEVELS_KPI",
    "GROUNDWATER_LATEST_DATE"
]

for key in keys:
    print("\n" + "=" * 70)
    print("KEY:", key)

    start = 0
    while True:
        pos = js.find(key, start)

        if pos == -1:
            break

        print("\n", js[max(0, pos - 500):pos + 1000])
        start = pos + len(key)