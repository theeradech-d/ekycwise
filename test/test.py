
import requests
import os
import json

# Configuration
API_BASE = "http://localhost:8000/v1"
AUTH = ("user", "user123")
IMAGE_PATH = os.path.join(os.path.dirname(__file__), "./test1.jpg")
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "output.txt")

def call_api(name, url, file_path, f_out):
    print(f"--- Testing {name} ---")
    print(f"URL: {url}")
    
    try:
        with open(file_path, "rb") as f:
            files = {"file": f}
            data = {"reference_id": f"test_{name}_{os.path.basename(file_path)}"}
            response = requests.post(url, auth=AUTH, files=files, data=data)
            
        print(f"Status: {response.status_code}")
        
        f_out.write(f"--- Testing {name} ---\n")
        f_out.write(f"URL: {url}\n")
        f_out.write(f"Status: {response.status_code}\n")
        
        if response.status_code == 200:
            result = response.json()
            formatted = json.dumps(result, indent=2)
            print("Success")
            f_out.write("Response:\n" + formatted + "\n")
        else:
            print("Failed")
            f_out.write("Error:\n" + response.text + "\n")
            
        f_out.write("\n")
        print("-" * 20)

    except Exception as e:
        print(f"Exception: {e}")
        f_out.write(f"Exception: {e}\n\n")

def run_tests():
    abs_image_path = os.path.abspath(IMAGE_PATH)
    if not os.path.exists(abs_image_path):
        print(f"Error: Image not found at {abs_image_path}")
        return

    with open(OUTPUT_PATH, "w") as f_out:
        # Test 1: Segment
        call_api("Segment", f"{API_BASE}/detect-segment", abs_image_path, f_out)
        
        # Test 2: Glare
        call_api("Glare", f"{API_BASE}/detect-glare", abs_image_path, f_out)

    print(f"Results saved to {os.path.abspath(OUTPUT_PATH)}")

if __name__ == "__main__":
    run_tests()
