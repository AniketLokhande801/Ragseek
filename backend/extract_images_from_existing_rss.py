from pymongo import MongoClient
import gridfs
from bs4 import BeautifulSoup
import requests
from urllib.parse import urlparse
import traceback

# Connect to MongoDB
client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
db = client["rss_data"]
rss_coll = db["rss_coll"]
fs = gridfs.GridFS(db, collection="image_coll")

def extract_images_from_content(content, entry_url, entry_title):
    soup = BeautifulSoup(content, 'html.parser')
    img_tags = soup.find_all('img')
    extracted_images = []
    
    for i, img in enumerate(img_tags):
        src = img.get('src')
        if not src:
            continue
            
        # Handle relative URLs
        if src.startswith('/'):
            parsed_url = urlparse(entry_url)
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            src = base_url + src
            
        try:
            print(f"Downloading image: {src}")
            response = requests.get(src, timeout=5)
            if response.status_code == 200:
                image_data = response.content
                content_type = response.headers.get('Content-Type', 'image/jpeg')
                
                # Store in GridFS
                image_id = fs.put(
                    image_data,
                    filename=f"rss_image_{entry_title}_{i}.jpg",
                    content_type=content_type,
                    source='rss',
                    source_url=entry_url,
                    source_title=entry_title
                )
                
                extracted_images.append(str(image_id))
                print(f"  Saved as image ID: {image_id}")
        except Exception as e:
            print(f"  Error downloading image: {e}")
            
    return extracted_images

# Get all RSS entries
print("Retrieving RSS entries...")
entries = list(rss_coll.find({}))
print(f"Found {len(entries)} RSS entries")

# Process each entry
for i, entry in enumerate(entries):
    print(f"\nProcessing entry {i+1}/{len(entries)}: {entry.get('title', 'Untitled')}")
    
    try:
        # Skip if already has images
        if 'images' in entry and entry['images']:
            print(f"  Entry already has {len(entry['images'])} images, skipping")
            continue
            
        # Extract images from content
        content = entry.get('content', '')
        if not content:
            print("  No content found, skipping")
            continue
            
        link = entry.get('link', '')
        title = entry.get('title', 'Untitled')
        
        extracted_images = extract_images_from_content(content, link, title)
        
        if extracted_images:
            # Update entry with image references
            rss_coll.update_one(
                {'_id': entry['_id']},
                {'$set': {'images': extracted_images}}
            )
            print(f"  Added {len(extracted_images)} images to entry")
        else:
            print("  No images found in content")
    
    except Exception as e:
        print(f"  Error processing entry: {e}")
        traceback.print_exc()

print("\nCompleted image extraction from RSS entries") 