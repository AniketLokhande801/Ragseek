import os
import sys
import io
from PIL import Image
import random
import matplotlib.pyplot as plt
from pymongo import MongoClient
import gridfs
from bson.objectid import ObjectId

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hybrid.hybrid import HybridSearch

def find_and_test_image():
    """Find a random image in GridFS and test search with it"""
    try:
        # Connect to MongoDB
        client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
        db = client["rss_data"]
        fs = gridfs.GridFS(db, collection="image_coll")
        
        # Find all images
        image_files = list(db["image_coll.files"].find({"source": "rss"}))
        
        if not image_files:
            print("No images found in GridFS!")
            return False
            
        print(f"Found {len(image_files)} images in GridFS")
        
        # Pick a random image
        test_image = random.choice(image_files)
        image_id = test_image["_id"]
        print(f"\nSelected random image: {test_image.get('filename', 'Unknown')}")
        print(f"Image ID: {image_id}")
        
        # Get image data
        grid_out = fs.get(image_id)
        image_data = grid_out.read()
        
        # Display the image
        img = Image.open(io.BytesIO(image_data))
        plt.figure(figsize=(10, 6))
        plt.imshow(img)
        plt.title("Test Image")
        plt.axis('off')
        plt.show()
        
        # Initialize HybridSearch
        searcher = HybridSearch()
        
        # Search for similar text
        print("\nSearching for related text...")
        results = searcher.hybrid_search(
            image_query=image_data,
            search_type="image2text",
            top_k=5
        )
        
        # Display results
        print(f"Found {len(results)} text results\n")
        for i, result in enumerate(results):
            print(f"Result {i+1}:")
            print(f"Score: {result['score']:.4f}")
            print(f"Title: {result['metadata'].get('title', 'Unknown')}")
            print(f"Text: {result['metadata'].get('text_chunk', 'No text')[:200]}...")
            print("-" * 80)
        
        return True
        
    except Exception as e:
        print(f"Error testing image search: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("=== TESTING IMAGE SEARCH ===")
    success = find_and_test_image()
    print("\n=== TEST COMPLETE ===")
    print(f"Success: {success}") 