import requests

url = "http://localhost:3000/api/extract"
headers = {
    "X-API-Token": "tbc_pub_2b590e2bb5414da1",
    "Content-Type": "application/json"
}
data = {
    "url": "https://www.facebook.com/share/p/14eVTd2Djwq/"
}

response = requests.post(url, json=data, headers=headers)
print(response.json())
