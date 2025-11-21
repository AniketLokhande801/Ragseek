import pickle
import os
import io
from PIL import Image

# Path to hybrid store
file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hybrid", "hybrid_store.pkl")

# Load the data
with open(file_path, "rb") as f:
    stored_data = pickle.load(f)

# Print what we have
print(f"Keys in stored_data: {stored_data.keys()}")
print(f"Number of text chunks: {len(stored_data.get('text_chunks', []))}")
print(f"Number of text metadata entries: {len(stored_data.get('text_metadata', []))}")
print(f"Number of image metadata entries: {len(stored_data.get('image_metadata', []))}")
print(f"Number of image data entries: {len(stored_data.get('image_data', []))}")

# Check if image_data exists in image_metadata
image_metadata = stored_data.get('image_metadata', [])
has_image_data = any('image_data' in meta for meta in image_metadata)
print(f"Do image metadata entries have 'image_data'? {has_image_data}")

# If we have image data, save one to verify
image_data = stored_data.get('image_data', [])
if image_data:
    try:
        # Save the first image to verify
        image = Image.open(io.BytesIO(image_data[0]))
        image.save("debug_image.jpg")
        print(f"Saved first image to debug_image.jpg")
        
        # Print metadata keys for first image
        if image_metadata:
            print(f"Keys in first image metadata: {image_metadata[0].keys()}")
    except Exception as e:
        print(f"Error saving debug image: {e}")
else:
    print("No image data found in the store.") 