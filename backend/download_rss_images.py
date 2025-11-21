import os
import sys
import traceback
from pymongo import MongoClient
import gridfs
from bson.objectid import ObjectId
import requests
from bs4 import BeautifulSoup
from PIL import Image
import io
from urllib.parse import urlparse

def download_rss_images():
    """Download images from RSS entries and store in GridFS"""
    try:
        # Connect to MongoDB
        client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
        db = client["rss_data"]
        rss_coll = db["rss_coll"]
        fs = gridfs.GridFS(db, collection="image_coll")
        
        # Get all RSS entries
        entries = list(rss_coll.find({}))
        print(f"Found {len(entries)} RSS entries")
        
        total_images_found = 0
        total_images_stored = 0
        
        # Process each entry
        for idx, entry in enumerate(entries):
            print(f"\nProcessing entry {idx+1}/{len(entries)}: {entry.get('title', 'Untitled')}")
            
            # Get content
            content = entry.get('content', '')
            if not content:
                print("  No content, skipping")
                continue
                
            # Parse HTML
            soup = BeautifulSoup(content, 'html.parser')
            img_tags = soup.find_all('img')
            print(f"  Found {len(img_tags)} image tags in content")
            
            # Skip if no images
            if not img_tags:
                continue
                
            # Store image IDs
            image_ids = []
            
            # Process each image
            for i, img in enumerate(img_tags):
                src = img.get('src')
                if not src:
                    continue
                    
                # Handle relative URLs
                if src.startswith('/'):
                    base_url = entry.get('link', '')
                    if base_url:
                        parsed_url = urlparse(base_url)
                        base = f"{parsed_url.scheme}://{parsed_url.netloc}"
                        src = base + src
                
                # Download image
                try:
                    print(f"  Downloading image {i+1}/{len(img_tags)}: {src}")
                    response = requests.get(src, timeout=10)
                    
                    if response.status_code == 200:
                        # Validate it's an actual image
                        try:
                            image_data = response.content
                            img_obj = Image.open(io.BytesIO(image_data))
                            
                            # Skip tiny images or blank images
                            if img_obj.width < 100 or img_obj.height < 100:
                                print(f"    Image too small ({img_obj.width}x{img_obj.height}), skipping")
                                continue
                                
                            # Store in GridFS
                            image_id = fs.put(
                                image_data,
                                filename=f"rss_image_{entry['_id']}_{i}.jpg",
                                content_type=response.headers.get('Content-Type', 'image/jpeg'),
                                source='rss',
                                entry_id=str(entry['_id']),
                                source_url=entry.get('link', ''),
                                source_title=entry.get('title', 'Unknown')
                            )
                            
                            image_ids.append(str(image_id))
                            total_images_stored += 1
                            print(f"    Stored as image ID: {image_id}")
                            
                        except Exception as e:
                            print(f"    Not a valid image: {e}")
                            
                    else:
                        print(f"    Failed to download: HTTP {response.status_code}")
                        
                except Exception as e:
                    print(f"    Error downloading: {e}")
            
            # Update RSS entry with image IDs
            if image_ids:
                total_images_found += len(image_ids)
                rss_coll.update_one(
                    {"_id": entry["_id"]},
                    {"$set": {"images": image_ids}}
                )
                print(f"  Updated entry with {len(image_ids)} images")
        
        print(f"\nCompleted processing {len(entries)} RSS entries")
        print(f"Total images found: {total_images_found}")
        print(f"Total images stored: {total_images_stored}")
        
        return {
            "success": True,
            "entries_processed": len(entries),
            "images_stored": total_images_stored
        }
        
    except Exception as e:
        print(f"Error downloading RSS images: {e}")
        traceback.print_exc()
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    print("=== DOWNLOADING RSS IMAGES ===")
    result = download_rss_images()
    print("=== DOWNLOAD COMPLETE ===")
    print(f"Success: {result['success']}") 