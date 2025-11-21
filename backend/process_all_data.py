import sys
import os
import shutil
import traceback
from pymongo import MongoClient
import gridfs
from bson.objectid import ObjectId
from services.process import process_and_store_embeddings
from services.rss_image_processor import process_rss_feeds

# Add path to import hybrid module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hybrid.hybrid import HybridSearch

def process_all_data():
    """Complete data processing pipeline"""
    try:
        print("=== STARTING COMPLETE DATA PROCESSING ===")
        
        # 1. Process RSS feeds (text content)
        print("\n=== PROCESSING RSS FEEDS ===")
        rss_result = process_rss_feeds()
        print(f"Added {rss_result['new_entries']} new entries and {rss_result['new_images']} new images")
        
        # 2. Connect to MongoDB
        print("\n=== CONNECTING TO MONGODB ===")
        client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
        db = client["rss_data"]
        fs = gridfs.GridFS(db, collection="image_coll")
        
        # 3. Check how many images are in GridFS
        image_files = list(db["image_coll.files"].find({"source": "rss"}))
        print(f"Found {len(image_files)} images in GridFS")
        
        if len(image_files) == 0:
            print("\n=== DOWNLOADING IMAGES FROM RSS CONTENT ===")
            from download_rss_images import download_rss_images
            download_result = download_rss_images()
            print(f"Downloaded {download_result.get('images_stored', 0)} images")
            
            # Refresh image count
            image_files = list(db["image_coll.files"].find({"source": "rss"}))
            print(f"Now have {len(image_files)} images in GridFS")
        
        # 4. Delete any existing pickle files
        print("\n=== CLEANING UP OLD DATA ===")
        pickle_files = [
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hybrid", "hybrid_store.pkl"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "vector_store.pkl")
        ]
        
        for pickle_file in pickle_files:
            if os.path.exists(pickle_file):
                print(f"Removing {pickle_file}")
                os.remove(pickle_file)
        
        # 5. Process text embeddings
        print("\n=== PROCESSING TEXT EMBEDDINGS ===")
        text_result = process_and_store_embeddings()
        print(f"Processed {text_result['num_chunks']} text chunks")
        
        # 6. Process hybrid embeddings
        print("\n=== PROCESSING HYBRID EMBEDDINGS ===")
        searcher = HybridSearch()
        hybrid_count = searcher.process_and_store_embeddings()
        print(f"Processed {hybrid_count} hybrid documents")
        
        # 7. Verify files were created
        print("\n=== VERIFYING FILES ===")
        for pickle_file in pickle_files:
            if os.path.exists(pickle_file):
                size_mb = os.path.getsize(pickle_file) / (1024 * 1024)
                print(f"✓ {pickle_file} created ({size_mb:.2f} MB)")
            else:
                print(f"✗ {pickle_file} not created!")
        
        print("\n=== DATA PROCESSING COMPLETE ===")
        
        return {
            "success": True,
            "text_chunks": text_result["num_chunks"],
            "hybrid_documents": hybrid_count,
            "image_count": len(image_files)
        }
        
    except Exception as e:
        print(f"Error processing data: {e}")
        traceback.print_exc()
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    result = process_all_data()
    print(f"\nSuccess: {result['success']}") 