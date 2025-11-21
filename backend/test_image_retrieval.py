import sys
import os
import pickle
import faiss
import io
from PIL import Image
import base64

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hybrid.hybrid import HybridSearch

def test_image_retrieval():
    """Test retrieving images for text queries"""
    print("Testing image retrieval from hybrid store...")
    
    # Initialize HybridSearch
    searcher = HybridSearch()
    
    # Test queries
    test_queries = [
        "news", 
        "economy", 
        "politics", 
        "technology",
        "weather",
        "sports"
    ]
    
    # Run text2image search for each query
    for query in test_queries:
        print(f"\nTesting query: '{query}'")
        results = searcher.hybrid_search(
            text_query=query,
            search_type="text2image",
            top_k=3
        )
        
        print(f"Found {len(results)} images for query '{query}'")
        
        # Check if we have images
        if results:
            # Save first image to file for verification
            result = results[0]
            if 'image_data' in result['metadata']:
                try:
                    image = Image.open(io.BytesIO(result['metadata']['image_data']))
                    filename = f"test_result_{query.replace(' ', '_')}.jpg"
                    image.save(filename)
                    print(f"Saved sample image to {filename}")
                    
                    # Also print base64 for frontend testing
                    image.thumbnail((300, 300))
                    buffered = io.BytesIO()
                    image.save(buffered, format="JPEG", quality=70)
                    img_str = base64.b64encode(buffered.getvalue()).decode()
                    print(f"Base64 image preview (truncated): {img_str[:50]}...")
                except Exception as e:
                    print(f"Error saving image: {e}")
            else:
                print("No image data found in result")

if __name__ == "__main__":
    test_image_retrieval() 