import os
import sys
from pymongo import MongoClient
import gridfs
from bson.objectid import ObjectId
import traceback
from PIL import Image
import io

# Add the parent directory to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def check_fix_image_references():
    """Check and fix image references in RSS entries"""
    try:
        print("Connecting to MongoDB...")
        client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
        db = client["rss_data"]
        rss_coll = db["rss_coll"]
        fs = gridfs.GridFS(db, collection="image_coll")
        
        # Get all RSS entries
        entries = list(rss_coll.find({}))
        print(f"Found {len(entries)} RSS entries")
        
        valid_images = 0
        invalid_images = 0
        
        # Check each entry with images
        for entry in entries:
            if 'images' not in entry or not entry['images']:
                continue
                
            valid_ids = []
            for img_id in entry['images']:
                try:
                    # Check if image exists in GridFS
                    img_oid = ObjectId(img_id) if not isinstance(img_id, ObjectId) else img_id
                    if fs.exists(img_oid):
                        # Verify image can be opened
                        grid_out = fs.get(img_oid)
                        img_data = grid_out.read()
                        try:
                            Image.open(io.BytesIO(img_data))
                            valid_ids.append(str(img_oid))
                            valid_images += 1
                        except Exception as e:
                            print(f"Invalid image data in GridFS for ID {img_id}: {e}")
                            invalid_images += 1
                    else:
                        print(f"Image ID {img_id} referenced in RSS entry {entry['_id']} not found in GridFS")
                        invalid_images += 1
                except Exception as e:
                    print(f"Error checking image {img_id}: {e}")
                    invalid_images += 1
            
            # Update entry with only valid image IDs
            if valid_ids != entry['images']:
                rss_coll.update_one(
                    {'_id': entry['_id']},
                    {'$set': {'images': valid_ids}}
                )
                print(f"Updated entry {entry['_id']} with {len(valid_ids)} valid image IDs")
        
        print(f"Completed image reference check:")
        print(f"- Valid images: {valid_images}")
        print(f"- Invalid/missing images: {invalid_images}")
        
        return {
            "success": True,
            "valid_images": valid_images,
            "invalid_images": invalid_images
        }
        
    except Exception as e:
        print(f"Error checking image references: {e}")
        traceback.print_exc()
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    print("=== CHECKING IMAGE REFERENCES ===")
    result = check_fix_image_references()
    print("=== CHECK COMPLETE ===")
    print(f"Success: {result['success']}") 