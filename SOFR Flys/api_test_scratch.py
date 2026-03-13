import requests
import json

def test_api():
    # TODO: Replace with your actual Bearer token
    token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoiYWNjZXNzIiwiZXhwIjoyMDg3NDYyODc4LCJpYXQiOjE3NzIxMDI4NzgsImp0aSI6IjcyMGU4NmEyOGE1ZTQ4ZDNhODdhYmEyM2IwZGJlNDhjIiwidXNlcl9pZCI6MzY5fQ.bUs-KmTnTh8Wcf-1X0UUV0LnYUs_R8YQmKAcM0LYw-E"
    
    url = "https://qh-api.corp.hertshtengroup.com/api/v2/ohlc/"
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    # Change these instruments to actual SOFR QH codes you use
    params = {
        "instruments": "SRAH24,SRAM24", 
        "interval": "1D",
        "count": 5
    }
    
    print(f"Fetching data from {url}...")
    try:
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            print("Successfully fetched data! Here is the JSON structure:")
            print("-" * 50)
            print(json.dumps(response.json(), indent=2))
            print("-" * 50)
        else:
            print(f"Failed! Status code: {response.status_code}")
            print("Response:", response.text)
            
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    test_api()
