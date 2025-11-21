from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import sys
import os
import io
from PIL import Image
import base64
import traceback
from bs4 import BeautifulSoup

# Import services
from services.process import search_similar_chunks, get_answer_from_chunks, process_and_store_embeddings
from services.model_singleton import initialize_models

# Add path to import hybrid module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hybrid.hybrid import HybridSearch

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize HybridSearch
searcher = HybridSearch()

# Initialize models at startup
print("Loading models at application startup...")
models = initialize_models()
print("Models loaded successfully!")

# Check if hybrid_store.pkl exists
hybrid_store_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
                                "hybrid", "hybrid_store.pkl")

if not os.path.exists(hybrid_store_path):
    print(f"Warning: Hybrid store file not found at {hybrid_store_path}")
    print("Attempting to process data and create embeddings...")
    try:
        # Run processing
        from services.rss_image_processor import process_rss_feeds
        feeds_result = process_rss_feeds()
        print(f"Added {feeds_result['new_entries']} new entries and {feeds_result['new_images']} new images")
        
        # Create embeddings
        hybrid_count = searcher.process_and_store_embeddings()
        print(f"Processed {hybrid_count} hybrid documents")
        
        if os.path.exists(hybrid_store_path):
            print("Successfully created hybrid_store.pkl")
        else:
            print("Error: Failed to create hybrid_store.pkl")
    except Exception as e:
        import traceback
        print(f"Error processing data: {e}")
        print("Continuing without processing data - some functionality may be limited.")
        traceback.print_exc()
else:
    print(f"Found existing hybrid store at {hybrid_store_path}")
    print("Hybrid search functionality should be available.")

# Add this helper function
def clean_html(html_content):
    """Remove HTML tags from content"""
    if not html_content:
        return ""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        return soup.get_text(separator=' ', strip=True)
    except:
        # Fallback to simple string replacement if BeautifulSoup fails
        return html_content.replace('<p>', '').replace('</p>', ' ').replace('<br>', ' ')

# Existing endpoint
@app.post("/api/ask")
async def ask_question(question: dict):
    try:
        # Extract question from the request
        query = question.get('question', '')
        if not query:
            return JSONResponse(
                status_code=400, 
                content={"error": "Question is required"}
            )
        
        # Find similar chunks
        similar_chunks = search_similar_chunks(query)
        
        # Get answer from chunks
        answer_data = get_answer_from_chunks(query, similar_chunks)

        # IMPORTANT ADDITION: Also get related images for the text query
        image_results = []
        try:
            # Get related images using text2image search (with FIXED parameters)
            image_search_results = searcher.hybrid_search(
                text_query=query,
                search_type="text2image",
                top_k=4   # Remove prefer_rss parameter
            )
            
            # Process images for frontend and deduplicate
            image_urls = set()  # Keep track of image URLs to avoid duplicates
            for result in image_search_results:
                try:
                    # Get image data correctly
                    image_data = None
                    if 'image_data' in result:
                        image_data = result['image_data']
                    elif 'metadata' in result and 'image_data' in result['metadata']:
                        image_data = result['metadata']['image_data']
                    else:
                        continue
                    
                    # Skip if we've seen this URL before
                    image_url = result['metadata'].get('link', '')
                    if image_url in image_urls:
                        continue
                    image_urls.add(image_url)
                    
                    # Process image correctly - ensure proper base64 encoding format
                    image = Image.open(io.BytesIO(image_data))
                    
                    # Ensure image is in RGB mode
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                        
                    # Resize to reasonable dimensions
                    image.thumbnail((800, 800))
                    
                    # Save with good quality
                    buffered = io.BytesIO()
                    image.save(buffered, format="JPEG", quality=85)
                    img_bytes = buffered.getvalue()
                    
                    # Encode properly with correct MIME type
                    img_base64 = base64.b64encode(img_bytes).decode('utf-8')
                    img_data_uri = f"data:image/jpeg;base64,{img_base64}"
                    
                    # Track the source
                    source = "RSS" if result['metadata'].get('from_rss', False) else "Custom"
                    
                    # Add to results with proper formatting
                    image_results.append({
                        "title": result['metadata'].get('title', 'Image'),
                        "score": f"{result['score'] * 100:.1f}%",  # Format as percentage with 1 decimal
                        "source": source,
                        "link": result['metadata'].get('link', ''),
                        "image": img_data_uri  # Use the properly formatted data URI
                    })
                except Exception as e:
                    print(f"Error processing result image: {str(e)}")
                    traceback.print_exc()
        except Exception as e:
            print(f"Error getting related images: {str(e)}")
            traceback.print_exc()  # Add more detailed error info
        
        # Return both text results and related images
        text_results = []
        for i, chunk in enumerate(similar_chunks[:2]):
            # Clean the text content before adding to results
            cleaned_text = clean_html(chunk['chunk'])
            
            text_results.append({
                "text": cleaned_text,  # Use cleaned text here
                "source": chunk['metadata']['title'],
                "url": chunk['metadata']['source_url']
            })
        
        return {
            "answer": answer_data["answer"],
            "confidence": answer_data["confidence"],
            "source_title": answer_data["source_title"],
            "source_url": answer_data["source_url"],
            "relevant_chunks": text_results,
            "related_images": image_results  # Include related images in the response
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/image-search")
async def image_search(query: str = Query(...)):
    """Search for images related to a text query"""
    try:
        print(f"Performing image search for query: {query}")

        # Initialize hybrid search
        searcher = HybridSearch()
        
        # Get image results
        results = searcher.hybrid_search(
            text_query=query,
            search_type="text2image",
            top_k=5
        )
        
        print(f"Found {len(results)} image results")
        
        # Format results for the frontend
        formatted_results = []
        for result in results:
            try:
                # Get image data
                if 'image_data' in result:
                    image_data = result['image_data']
                elif 'metadata' in result and 'image_data' in result['metadata']:
                    image_data = result['metadata']['image_data']
                else:
                    continue
                
                # Process image in the same way as the /api/ask endpoint
                image = Image.open(io.BytesIO(image_data))
                
                # Ensure RGB mode
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                    
                # Resize
                image.thumbnail((800, 800))
                
                # Save with good quality
                buffered = io.BytesIO()
                image.save(buffered, format="JPEG", quality=85)
                img_bytes = buffered.getvalue()
                
                # Encode properly
                img_base64 = base64.b64encode(img_bytes).decode('utf-8')
                img_data_uri = f"data:image/jpeg;base64,{img_base64}"
                
                # Add to results with proper formatting
                formatted_results.append({
                    "title": result['metadata'].get('title', 'Untitled'),
                    "source": result['metadata'].get('source', 'Unknown'),
                    "score": f"{result['score'] * 100:.1f}%",
                    "link": result['metadata'].get('link', ''),
                    "image": img_data_uri
                })
            except Exception as e:
                print(f"Error processing image: {str(e)}")
                traceback.print_exc()
        
        print(f"Formatted {len(formatted_results)} results for frontend")
        
        return {"results": formatted_results}
        
    except Exception as e:
        traceback.print_exc()
        return {"error": str(e)}

@app.post("/api/image-search")
async def image_upload_search(image: UploadFile = File(...)):
    """Search using an uploaded image"""
    try:
        print(f"Processing image upload search with file: {image.filename}")
        
        # Read image file
        image_bytes = await image.read()
        
        # Initialize hybrid search
        try:
            searcher = HybridSearch()
        except Exception as e:
            print(f"Error initializing HybridSearch: {e}")
            print("Continuing with fallback functionality")
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Error connecting to database. Please try again later.",
                    "details": str(e)
                }
            )
        
        # Get query image and text results
        text_results = []
        try:
            print("Getting text results for image...")
            # Get text results using the improved direct search approach
            text_search_results = searcher.hybrid_search(
                image_query=image_bytes,
                search_type="image2text",
                top_k=5  # Using a reasonable number of results
            )
            
            print(f"Raw text search results: {len(text_search_results)} items")
            
            # Debug: Print available metadata fields
            if text_search_results:
                print("Retrieved text results:")
                for i, result in enumerate(text_search_results):
                    if 'metadata' in result:
                        print(f"Result {i+1} - Title: {result['metadata'].get('title', 'No title')}")
                        print(f"Score: {result.get('score', 0):.4f}")
                        # Print content sample if available
                        for field in ['text_chunk', 'text_content', 'content']:
                            if field in result['metadata'] and result['metadata'][field]:
                                content_text = result['metadata'][field]
                                print(f"Content sample ({len(content_text)} chars): {content_text[:150]}...")
                                break
            else:
                print("No text results returned from searcher.hybrid_search")
            
            # Format text results for the frontend
            for result in text_search_results:
                if result['type'] == 'text':
                    # Extract the text content from metadata
                    text_content = ""
                    for field in ['text_chunk', 'text_content', 'content', 'chunk']:
                        if field in result['metadata'] and result['metadata'][field]:
                            text_content = result['metadata'][field]
                            break
                    
                    # Skip if no content
                    if not text_content:
                        print(f"Skipping result with no content: {result['metadata'].get('title', 'Untitled')}")
                        continue
                        
                    # Clean HTML if present
                    if '<' in text_content and '>' in text_content:
                        text_content = clean_html(text_content)
                    
                    # Format for frontend with a cleaner preview
                    text_result = {
                        "metadata": {
                            "title": result['metadata'].get('title', 'Untitled'),
                            "text_chunk": text_content[:800] if text_content else "",
                            "source_url": result['metadata'].get('link', result['metadata'].get('source_url', ''))
                        },
                        "score": f"{result['score'] * 100:.1f}%"
                    }
                    
                    text_results.append(text_result)
                    print(f"Added formatted text result: {text_result['metadata']['title']}")
            
            print(f"Final formatted text results: {len(text_results)}")
            
            # If no results found, add a default message
            if not text_results:
                text_results.append({
                    "metadata": {
                        "title": "No Matches Found",
                        "text_chunk": "No relevant text content was found for this image. Try another image or search with text.",
                        "source_url": ""
                    },
                    "score": "0.0%"
                })
                print("Added default 'no results' message")
                
        except Exception as e:
            print(f"Error in image-to-text search: {str(e)}")
            traceback.print_exc()
            # Add a message for the frontend if an error occurred
            text_results.append({
                "metadata": {
                    "title": "Error Processing Text Results",
                    "text_chunk": f"An error occurred while processing text results: {str(e)}. Images may still be available.",
                    "source_url": ""
                },
                "score": "0.0%"
            })
        
        # Get similar images
        formatted_image_results = []
        try:
            image_results = searcher.hybrid_search(
                image_query=image_bytes,
                search_type="image2image",
                top_k=4
            )
            
            # Format image results
            for result in image_results:
                try:
                    # Get image data correctly
                    image_data = None
                    if 'image_data' in result:
                        image_data = result['image_data']
                    elif 'metadata' in result and 'image_data' in result['metadata']:
                        image_data = result['metadata']['image_data']
                    else:
                        continue
                    
                    # Process image
                    image = Image.open(io.BytesIO(image_data))
                    
                    # Ensure RGB mode
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                        
                    # Resize to reasonable dimensions
                    image.thumbnail((800, 800))
                    
                    # Save with good quality
                    buffered = io.BytesIO()
                    image.save(buffered, format="JPEG", quality=85)
                    img_bytes = buffered.getvalue()
                    
                    # Encode properly with correct MIME type
                    img_base64 = base64.b64encode(img_bytes).decode('utf-8')
                    img_data_uri = f"data:image/jpeg;base64,{img_base64}"
                    
                    # Add to results with proper formatting
                    formatted_image_results.append({
                        "title": result['metadata'].get('title', 'Image'),
                        "score": f"{result['score'] * 100:.1f}%",
                        "source": "Similar Image",
                        "link": result['metadata'].get('link', ''),
                        "image": img_data_uri
                    })
                except Exception as e:
                    print(f"Error processing result image: {str(e)}")
                    traceback.print_exc()
            
            print(f"Found {len(formatted_image_results)} image results")
        except Exception as e:
            print(f"Error in image-to-image search: {str(e)}")
            traceback.print_exc()
        
        # Return what we have, even if one of the searches failed
        response = {
            "text_results": text_results,
            "image_results": formatted_image_results
        }
        print(f"Returning response with {len(text_results)} text results and {len(formatted_image_results)} image results")
        return response
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )

@app.post("/api/process-embeddings")
async def process_embeddings():
    try:
        # Process text embeddings
        text_result = process_and_store_embeddings()
        
        # Process hybrid embeddings (text + images)
        hybrid_count = searcher.process_and_store_embeddings()
        
        return {
            "success": True,
            "text_chunks": text_result["num_chunks"],
            "hybrid_documents": hybrid_count,
            "message": f"Processed {text_result['num_chunks']} text chunks and {hybrid_count} hybrid documents"
        }
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={"error": str(e), "success": False}
        )

if __name__ == "__main__":
    import multiprocessing
    multiprocessing.set_start_method('spawn')
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True) 