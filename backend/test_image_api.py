import requests
import base64
import io
from PIL import Image

# Test the image search API
response = requests.get("http://localhost:8000/api/image-search?query=budget")
data = response.json()

print(f"Got {len(data.get('results', []))} results")

# Try to save the first image to verify it's valid
if data.get('results') and len(data['results']) > 0:
    img_data = data['results'][0]['image']
    # Extract the base64 part
    img_data = img_data.split(",")[1]
    # Decode and save
    with open("test_image.jpg", "wb") as f:
        f.write(base64.b64decode(img_data))
    print("Saved first image to test_image.jpg") 