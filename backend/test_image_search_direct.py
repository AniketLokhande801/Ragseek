import os
import sys
import traceback
from PIL import Image
import io
import base64

# Add parent directory to path so we can import hybrid
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hybrid.hybrid import HybridSearch

def test_image_search(query="budget"):
    """Test image search directly using the HybridSearch class"""
    try:
        print(f"Testing image search with query: {query}")
        
        # Initialize the searcher
        searcher = HybridSearch()
        
        # Perform the search
        results = searcher.hybrid_search(
            text_query=query,
            search_type="text2image",
            top_k=5
        )
        
        print(f"Got {len(results)} results")
        
        # Verify and save each image
        for i, result in enumerate(results):
            print(f"\nResult {i+1}:")
            print(f"Title: {result['metadata'].get('title', 'Untitled')}")
            print(f"Score: {result['score']:.4f}")
            
            # Get the image data
            if 'image_data' in result:
                image_data = result['image_data']
            elif 'metadata' in result and 'image_data' in result['metadata']:
                image_data = result['metadata']['image_data']
            else:
                print(f"No image data found in result {i+1}")
                continue
                
            # Save the image to verify it's valid
            try:
                img = Image.open(io.BytesIO(image_data))
                img_path = f"test_image_{i+1}.jpg"
                img.save(img_path)
                print(f"✓ Saved image to {img_path}")
                
                # Show image dimensions
                print(f"Image dimensions: {img.size[0]}x{img.size[1]} pixels")
                print(f"Image mode: {img.mode}")
            except Exception as e:
                print(f"× Error processing image: {e}")
        
        return True
    except Exception as e:
        print(f"Error testing image search: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Get query from command line if provided
    query = sys.argv[1] if len(sys.argv) > 1 else "budget"
    success = test_image_search(query)
    print(f"\nTest {'succeeded' if success else 'failed'}") 