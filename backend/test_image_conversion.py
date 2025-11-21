import base64
import io
from PIL import Image
from pymongo import MongoClient
import gridfs
from bson.objectid import ObjectId
import os

# Connect to MongoDB
client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
db = client["rss_data"]
fs = gridfs.GridFS(db, collection="image_coll")

# Get a sample image from GridFS
image_files = list(db["image_coll.files"].find({"source": "rss"}).limit(1))
if image_files:
    # Get the image data
    img_id = image_files[0]["_id"]
    grid_file = fs.get(img_id)
    image_data = grid_file.read()
    
    # Process and convert to data URI
    try:
        # Open and convert
        image = Image.open(io.BytesIO(image_data))
        
        # Ensure RGB mode
        if image.mode != 'RGB':
            image = image.convert('RGB')
            
        # Resize
        image.thumbnail((800, 800))
        
        # Save to buffer
        buffered = io.BytesIO()
        image.save(buffered, format="JPEG", quality=85)
        img_bytes = buffered.getvalue()
        
        # Create data URI
        img_base64 = base64.b64encode(img_bytes).decode('utf-8')
        img_data_uri = f"data:image/jpeg;base64,{img_base64}"
        
        # Save as HTML for testing
        html = f"""
        <!DOCTYPE html>
        <html>
        <head><title>Image Test</title></head>
        <body>
            <h1>Image Test</h1>
            <img src="{img_data_uri}" alt="Test Image" style="max-width:800px">
            <p>Image ID: {img_id}</p>
            <p>Data URI Length: {len(img_data_uri)}</p>
        </body>
        </html>
        """
        
        with open("image_test.html", "w") as f:
            f.write(html)
            
        print(f"Created test HTML file: {os.path.abspath('image_test.html')}")
        print(f"Data URI starts with: {img_data_uri[:50]}...")
        print(f"Image dimensions: {image.size}")
        
    except Exception as e:
        print(f"Error processing image: {e}")
        import traceback
        traceback.print_exc()
else:
    print("No images found in GridFS") 