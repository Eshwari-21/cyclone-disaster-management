import requests
import re

url = "https://apwrims.ap.gov.in"

response = requests.get(url, timeout=30)

print("Status:", response.status_code)

scripts = re.findall(
    r'<script[^>]+src=["\']([^"\']+)',
    response.text
)

print("\nJavaScript files:")
for script in scripts:
    print(script)