import sys
import os
import gridfs
from pymongo import MongoClient
from PIL import Image
import io

# Add the parent directory to the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hybrid.hybrid import HybridSearch

def check_image_extraction():
    # Connect to MongoDB
    client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
    db = client["rss_data"]
    rss_collection = db["rss_coll"]
    fs = gridfs.GridFS(db, collection="image_coll")
    
    # Count images in GridFS
    image_count = db["image_coll.files"].count_documents({})
    print(f"Found {image_count} images in GridFS")
    
    # Check if images can be retrieved and displayed
    if image_count > 0:
        # Get a sample image
        sample_image = list(db["image_coll.files"].find({}).limit(1))[0]
        image_id = sample_image["_id"]
        
        try:
            # Retrieve the image
            grid_out = fs.get(image_id)
            image_data = grid_out.read()
            
            # Try to open it as an image
            image = Image.open(io.BytesIO(image_data))
            print(f"Successfully retrieved and verified image: {sample_image['filename']}")
            print(f"Image size: {image.size}")
            
            # Save the image to verify
            image.save("sample_image.jpg")
            print("Saved image to sample_image.jpg for verification")
        except Exception as e:
            print(f"Error retrieving or processing image: {e}")
    
    # Check hybrid_store.pkl
    store_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
                              "hybrid", "hybrid_store.pkl")
    
    if os.path.exists(store_path):
        print(f"hybrid_store.pkl exists at {store_path}")
        print(f"File size: {os.path.getsize(store_path) / (1024*1024):.2f} MB")
    else:
        print(f"hybrid_store.pkl not found at {store_path}")
    
    # Try a sample text-to-image search
    print("\nTesting text-to-image search...")
    searcher = HybridSearch()
    test_query = "news"  # A general query term that should match something
    
    try:
        results = searcher.hybrid_search(
            text_query=test_query,
            search_type="text2image",
            top_k=3
        )
        
        print(f"Found {len(results)} images for text query '{test_query}'")
        if results:
            for i, result in enumerate(results):
                print(f"Result {i+1}: Score {result['score']:.4f}, Title: {result['metadata'].get('title', 'Untitled')}")
    except Exception as e:
        print(f"Error during text-to-image search: {e}")
    
    print("\nDiagnostic check complete!")

if __name__ == "__main__":
    check_image_extraction() 