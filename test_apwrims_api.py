
import requests

url = "https://apwrims.ap.gov.in/api/v2/gwlevels/table"

payload = {
    "aggr": "SUM",
    "component": "GROUNDWATER",
    "summary": False,
    "sUUID": "6f86292b-dd9a-4987-bb8f-c3940263b349",
    "pDate": "2018",
    "timePeriod": "MONSOON",
    "src": "AWS",
    "page": "MANUAL",
    "sDate": "20261201",
    "eDate": "20261213",
    "source": "MANUAL",
    "cType": "DISTRICT",
    "pUUID": "6f86292b-dd9a-4987-bb8f-c3940263b349",
    "view": "ADMIN",
    "lType": "STATE",
    "format": "yyyyMMdd"
}

response = requests.post(url, json=payload, timeout=30)
response.raise_for_status()

data = response.json()

target_districts = [
    "Anakapalli",
    "Kakinada",
    "Srikakulam",
    "Visakhapatnam",
    "Vizianagaram"
]

for district in data:
    if district["locationName"] in target_districts:
        gw = district.get("groundwaterDataMap", {})

        print("\nDistrict:", district["locationName"])
        print("Area:", district.get("locArea"))

        for period in ["premonsoon", "currentAvailable",
                       "previousMonth", "currentMonsoonStart"]:
            values = gw.get(period, {})
            print(
                period,
                "Level:", values.get("totalLevelValue1"),
                "Storage:", values.get("totalStorage1")
            )

import json

for district in data:
    if district["locationName"] == "Srikakulam":
        print(json.dumps(district, indent=4))
        break
