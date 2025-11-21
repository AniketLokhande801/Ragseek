import os
import sys
import traceback
from pymongo import MongoClient
import gridfs
from bson.objectid import ObjectId

# Add the parent directory to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hybrid.hybrid import HybridSearch

def rebuild_hybrid_store():
    """Completely rebuild the hybrid store from scratch"""
    try:
        print("Connecting to MongoDB...")
        client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
        db = client["rss_data"]
        
        # Clear existing hybrid store file
        store_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
                                 "hybrid", "hybrid_store.pkl")
        if os.path.exists(store_path):
            print(f"Removing existing hybrid_store.pkl...")
            os.remove(store_path)
        
        # Initialize hybrid search
        print("Initializing HybridSearch...")
        searcher = HybridSearch()
        
        # Process and store embeddings
        print("Processing documents and building embeddings...")
        document_count = searcher.process_and_store_embeddings()
        
        print(f"Successfully rebuilt hybrid store with {document_count} documents")
        
        # Verify store was created
        if os.path.exists(store_path):
            print(f"Hybrid store created at {store_path}")
            print(f"File size: {os.path.getsize(store_path) / (1024*1024):.2f} MB")
        else:
            print("Error: Hybrid store file was not created!")
            
        return {"success": True, "document_count": document_count}
    except Exception as e:
        print(f"Error rebuilding hybrid store: {e}")
        traceback.print_exc()
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    print("=== REBUILDING HYBRID STORE ===")
    result = rebuild_hybrid_store()
    print("=== REBUILD COMPLETE ===")
    print(f"Success: {result['success']}") 