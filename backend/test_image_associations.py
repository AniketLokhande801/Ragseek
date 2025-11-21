import os
import sys
from pymongo import MongoClient
import gridfs
from bson.objectid import ObjectId
import io
from PIL import Image, ImageDraw, ImageFont
import base64

# Add the parent directory to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hybrid.hybrid import HybridSearch

def display_image(image_data, save_path=None, title=None):
    """Display an image with a title bar"""
    try:
        img = Image.open(io.BytesIO(image_data))
        
        # Create a title bar if a title is provided
        if title:
            # Get original image dimensions
            width, height = img.size
            
            # Create new image with title bar
            title_height = 30
            combined = Image.new('RGB', (width, height + title_height), (50, 50, 50))
            combined.paste(img, (0, title_height))
            
            # Draw title text
            draw = ImageDraw.Draw(combined)
            try:
                # Try to load a font (fallback to default if not available)
                font = ImageFont.truetype("arial.ttf", 12)
            except IOError:
                font = ImageFont.load_default()
                
            # Draw text (centered)
            text_width = font.getlength(title) if hasattr(font, 'getlength') else len(title) * 8
            draw.text(((width - text_width) // 2, 5), title, fill=(255, 255, 255), font=font)
            
            img = combined
        
        if save_path:
            img.save(save_path)
            print(f"Image saved to {save_path}")
            
        return img
    except Exception as e:
        print(f"Error displaying image: {e}")
        return None

def test_text_to_image_association():
    """Test text-to-image associations with different queries"""
    searcher = HybridSearch()
    
    test_queries = [
        "india news",
        "cricket",
        "sports",
        "technology",
        "election",
        "finance"
    ]
    
    os.makedirs("test_results", exist_ok=True)
    
    for query in test_queries:
        print(f"\nTesting query: '{query}'")
        
        # Get text-to-image results
        results = searcher.hybrid_search(
            text_query=query, 
            search_type="text2image",
            top_k=3,
            prefer_rss=True
        )
        
        print(f"Found {len(results)} images for query '{query}'")
        
        # Save results
        for i, result in enumerate(results):
            if 'image_data' in result['metadata']:
                image_data = result['metadata']['image_data']
                title = result['metadata'].get('title', 'Unknown')
                source = "RSS" if result['metadata'].get('from_rss', True) else "Custom"
                score = result['score']
                
                save_path = f"test_results/{query.replace(' ', '_')}_{i}.jpg"
                display_title = f"{title[:30]}... [{source}] (Score: {score:.2f})"
                
                display_image(image_data, save_path, display_title)

def test_image_to_text_association(test_image_path):
    """Test image-to-text association with a sample image"""
    searcher = HybridSearch()
    
    try:
        # Load test image
        with open(test_image_path, "rb") as f:
            image_data = f.read()
        
        # Display the query image
        display_image(image_data, "test_results/query_image.jpg", "Query Image")
        
        # Get image-to-text results
        results = searcher.hybrid_search(
            image_query=image_data, 
            search_type="image2text",
            top_k=5
        )
        
        print(f"\nFound {len(results)} text results for image query")
        
        # Save results
        with open("test_results/text_results.txt", "w") as f:
            for i, result in enumerate(results):
                chunk = result['metadata'].get('text_chunk', 'No text')
                title = result['metadata'].get('title', 'Unknown')
                score = result['score']
                
                text = f"Result {i+1}:\n"
                text += f"Title: {title}\n"
                text += f"Score: {score:.2f}\n"
                text += f"Text: {chunk}\n"
                text += "-" * 80 + "\n\n"
                
                f.write(text)
                print(text)
    
    except Exception as e:
        print(f"Error in image-to-text test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("=== TESTING TEXT-TO-IMAGE ASSOCIATIONS ===")
    test_text_to_image_association()
    
    # Test image-to-text if you have a test image
    test_image_path = "test_image.jpg"  # Provide a test image
    if os.path.exists(test_image_path):
        print("\n=== TESTING IMAGE-TO-TEXT ASSOCIATIONS ===")
        test_image_to_text_association(test_image_path)
    else:
        print(f"\nTest image not found at {test_image_path}. Skipping image-to-text test.") 