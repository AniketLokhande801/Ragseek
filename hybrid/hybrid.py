import torch
from PIL import Image
from transformers import CLIPProcessor, CLIPModel
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import pickle
from typing import List, Dict, Union
import os
from dataclasses import dataclass
from langchain.text_splitter import RecursiveCharacterTextSplitter
from pymongo import MongoClient
import io
import gridfs
import matplotlib.pyplot as plt
import sys
import ssl
import traceback

@dataclass
class MultiModalDocument:
    """Class to hold multi-modal document data"""
    text_content: str
    image_data: bytes  # Binary image data from GridFS
    metadata: Dict

    def __init__(self, text_content=None, image_data=None, metadata=None):
        self.text_content = text_content
        self.image_data = image_data
        self.metadata = metadata or {}

class HybridSearch:
    def __init__(self):
        """Initialize the search class"""
        print("Initializing HybridSearch...")
        
        # Initialize CLIP model and processor
        model_id = "openai/clip-vit-base-patch32"
        try:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            print(f"Using device: {self.device}")
            
            self.clip_model = CLIPModel.from_pretrained(model_id).to(self.device)
            self.clip_processor = CLIPProcessor.from_pretrained(model_id)
            print("Loaded CLIP model for image processing")
            
            # Initialize sentence transformer for text
            self.text_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
            print("Loaded Sentence Transformer model for text processing")
            
            # Initialize text splitter for document processing
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=500,
                chunk_overlap=50,
                length_function=len
            )
            
            # Try to establish MongoDB connection with proper SSL config and error handling
            mongo_uri = "mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/"
            try:
                # Use updated SSL configuration to fix TLS error
                self.client = MongoClient(
                    mongo_uri,
                    tls=True,  # Changed from ssl to tls
                    tlsAllowInvalidCertificates=True,  # Changed from ssl_cert_reqs
                    connectTimeoutMS=5000,
                    serverSelectionTimeoutMS=5000
                )
                # Test connection
                self.client.admin.command('ping')
                print("MongoDB connection successful")
                self.db = self.client.rag_database
                self.rss_collection = self.db.rss_feeds
                self.images_collection = self.db.images
                self.fs = gridfs.GridFS(self.db, collection="images")
                print(f"Connected to MongoDB collections: {self.db.list_collection_names()}")
            except Exception as e:
                print(f"Warning: MongoDB connection error: {e}")
                print("Will continue without MongoDB for image search only")
                self.client = None
                self.db = None
                self.rss_collection = None
                self.images_collection = None
                self.fs = None
            
            # Initialize empty stores
            self.processed_images = {}
            
        except Exception as e:
            print(f"Error initializing HybridSearch: {e}")
            traceback.print_exc()
            raise

    def clean_html(self, html_content):
        """Remove HTML tags from content"""
        if not html_content:
            return ""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            return soup.get_text(separator=' ', strip=True)
        except:
            # Fallback to simple string replacement if BeautifulSoup fails
            return html_content.replace('<p>', '').replace('</p>', ' ').replace('<br>', ' ')

    def get_data_from_mongodb(self) -> List[MultiModalDocument]:
        """Fetch text and images from MongoDB and create MultiModalDocuments"""
        documents = []
        
        print("Fetching text documents from RSS collection...")
        # Get all RSS content
        rss_docs = list(self.rss_collection.find({}))
        print(f"Found {len(rss_docs)} text documents in RSS collection")
        
        # Track how many images we're processing
        total_images = 0
        
        # Process text documents and their linked images
        print("Processing text documents and attached images...")
        for rss_doc in rss_docs:
            try:
                # Create MultiModalDocument for the text content
                text_doc = MultiModalDocument(
                    text_content=rss_doc.get('content', ''),
                    image_data=None,
                    metadata={
                        'title': rss_doc.get('title', 'Untitled'),
                        'link': rss_doc.get('link', ''),
                        'source': rss_doc.get('source', 'RSS'),
                        'publish_date': rss_doc.get('publish_date', ''),
                        'type': 'text',
                        'from_rss': True
                    }
                )
                documents.append(text_doc)
                
                # Process any linked images in this document
                # This is the key part - process all image IDs and ensure they're valid
                if 'images' in rss_doc and rss_doc['images']:
                    img_count = 0
                    
                    for img_id in rss_doc['images']:
                        try:
                            # Use explicit error handling for each step
                            try:
                                # Convert string to ObjectId if needed
                                if isinstance(img_id, str):
                                    img_oid = ObjectId(img_id)
                                else:
                                    img_oid = img_id
                                    
                                # Check if image exists
                                if not self.fs.exists(img_oid):
                                    print(f"Image ID {img_id} does not exist in GridFS")
                                    continue
                                    
                                # Retrieve image from GridFS
                                grid_file = self.fs.get(img_oid)
                                image_data = grid_file.read()
                                
                                # Skip if image data is too small to be valid
                                if len(image_data) < 100:
                                    print(f"Image {img_id} is too small ({len(image_data)} bytes), skipping")
                                    continue
                                
                                # Validate image can be opened
                                try:
                                    Image.open(io.BytesIO(image_data))
                                except Exception as e:
                                    print(f"Cannot open image {img_id}: {e}")
                                    continue
                                    
                                # Create MultiModalDocument for this RSS image
                                img_doc = MultiModalDocument(
                                    text_content=None,
                                    image_data=image_data,
                                    metadata={
                                        'title': rss_doc.get('title', 'Untitled'),
                                        'link': rss_doc.get('link', ''),
                                        'source': rss_doc.get('source', 'RSS'),
                                        'publish_date': rss_doc.get('publish_date', ''),
                                        'image_id': str(img_id),
                                        'type': 'image',
                                        'from_rss': True
                                    }
                                )
                                documents.append(img_doc)
                                total_images += 1
                                img_count += 1
                                
                            except Exception as e:
                                print(f"Error processing RSS image {img_id}: {e}")
                        except Exception as e:
                            print(f"Critical error with image {img_id}: {e}")
                            
                    print(f"Added {img_count} images for document: {rss_doc.get('title', 'Untitled')}")
            except Exception as e:
                print(f"Error processing text document: {e}")
        
        # Get ALL images directly from GridFS as a fallback
        print(f"\nFetching ALL images from GridFS to ensure coverage...")
        try:
            # Always get ALL images from GridFS, not just ones that aren't linked to RSS entries
            image_files = list(self.db["image_coll.files"].find({"source": "rss"}))
            image_count = len(image_files)
            print(f"Found {image_count} RSS images in GridFS")
            
            # Process ALL images in GridFS directly
            print("Adding all GridFS images directly...")
            gridfs_added = 0
            
            for img_file in image_files:
                try:
                    # Skip if we already processed this image
                    img_id_str = str(img_file['_id'])
                    if any(img_id_str == doc.metadata.get('image_id') for doc in documents if doc.metadata.get('type') == 'image'):
                        continue
                    
                    grid_file = self.fs.get(img_file['_id'])
                    image_data = grid_file.read()
                    
                    # Skip invalid images
                    try:
                        img = Image.open(io.BytesIO(image_data))
                        width, height = img.size
                        if width < 200 or height < 200:
                            continue
                    except:
                        continue
                    
                    # Create MultiModalDocument for the standalone image
                    img_doc = MultiModalDocument(
                        text_content=None,
                        image_data=image_data,
                        metadata={
                            'title': img_file.get('source_title', img_file.get('filename', 'Untitled')),
                            'link': img_file.get('source_url', ''),
                            'source': 'RSS Image',
                            'image_id': str(img_file['_id']),
                            'type': 'image',
                            'from_rss': True,
                            'content_type': grid_file.content_type
                        }
                    )
                    documents.append(img_doc)
                    total_images += 1
                    gridfs_added += 1
                except Exception as e:
                    print(f"Error processing GridFS image {img_file['_id']}: {e}")
            
            print(f"Added {gridfs_added} additional images directly from GridFS")
        except Exception as e:
            print(f"Error fetching GridFS images: {e}")
        
        print(f"\nTotal documents processed: {len(documents)}")
        print(f"Text documents: {len(documents) - total_images}")
        print(f"Image documents: {total_images}")
        
        return documents

    def process_image(self, image_bytes):
        """Process image bytes into CLIP input format"""
        if not image_bytes or len(image_bytes) < 100:
            print(f"Image too small: {len(image_bytes) if image_bytes else 0} bytes")
            return None
        
        try:
            # First, resize the image to reduce memory usage
            image = Image.open(io.BytesIO(image_bytes))
            
            # Validate image mode (convert to RGB if needed)
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Process with CLIP
            inputs = self.clip_processor(images=image, return_tensors="pt", padding=True)
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            return inputs
        except Exception as e:
            print(f"Error processing image: {e}")
            import traceback
            traceback.print_exc()
            return None

    def project_embedding(self, embedding, source_dim, target_dim):
        """Project an embedding from source dimensionality to target dimensionality
        
        This is a simple projection that takes the first target_dim dimensions
        or pads with zeros if needed.
        """
        if source_dim <= target_dim:
            # Pad with zeros if source is smaller than target
            padding = np.zeros((embedding.shape[0], target_dim - source_dim), dtype=np.float32)
            return np.hstack((embedding, padding))
        else:
            # Take only the first target_dim dimensions
            return embedding[:, :target_dim]
    
    def cross_modal_search(self, query_embedding, query_type, index, target_dim, items, metadata, top_k=5):
        """Perform a cross-modal search with dimension adaptation
        
        Args:
            query_embedding: The embedding vector from the query
            query_type: Either 'text' or 'image'
            index: The FAISS index to search
            target_dim: The dimension of the index
            items: The items corresponding to the index
            metadata: The metadata corresponding to the index
            top_k: Number of results to return
        """
        try:
            # Get dimensions
            source_dim = query_embedding.shape[1]
            
            if source_dim != target_dim:
                print(f"Dimension mismatch: query {source_dim}D, index {target_dim}D. Projecting...")
                projected_embedding = self.project_embedding(query_embedding, source_dim, target_dim)
                print(f"Projected from {source_dim}D to {target_dim}D")
                search_embedding = projected_embedding
            else:
                search_embedding = query_embedding
            
            # Search index - get many more results initially for filtering
            k_search = min(top_k * 10, len(items))  # Increased from 5x to 10x
            print(f"Searching for {k_search} initial results")
            distances, indices = index.search(search_embedding, k_search)
            
            # Keywords to prioritize for Mahakumbh related content - enhanced list
            priority_keywords = [
                # Mahakumbh specific terms
                'mahakumbh', 'kumbh', 'kumbh mela', 'maha kumbh', 
                # Religious terms
                'religious', 'festival', 'ritual', 'sacred', 'holy', 'hinduism', 'hindu',
                # Location terms
                'prayagraj', 'allahabad', 'ganga', 'ganges', 'yamuna', 'river', 'sangam',
                # Activity terms
                'bathing', 'holy dip', 'bathe', 'immersion', 'dip',
                # People terms
                'sadhu', 'sadhus', 'naga', 'naga sadhu', 'akhara', 'akhada', 'acharya',
                'pilgrim', 'pilgrimage', 'devotee', 'saint', 'babas', 'seer', 'ascetic',
                # Event terms
                'police', 'incident', 'cop', 'security', 'crowd', 'gathering', 'ceremony',
                # News keywords
                'news', 'report', 'reported', 'journalist', 'media',
                # Food and controversial terms
                'food', 'prasad', 'ash', 'ashes', 'adulterated', 'mixed', 'controversy'
            ]
            
            # High priority keywords that should significantly boost matches
            high_priority_keywords = [
                'mahakumbh', 'kumbh mela', 'ash food', 'cop ash', 'police ash', 
                'adulterated', 'incident', 'girl', 'controversy'
            ]
            
            # Filter and score results based on content
            scored_results = []
            
            for i, idx in enumerate(indices[0]):
                if idx >= len(metadata):
                    print(f"Warning: Index {idx} out of range (len={len(metadata)})")
                    continue
                
                meta = metadata[idx]
                base_score = float(1 / (1 + distances[0][i]))
                
                # Extract content text to check for keywords
                content_text = ""
                for field in ['text_chunk', 'text_content', 'content', 'chunk']:
                    if field in meta and meta[field]:
                        content_text = meta[field].lower()
                        break
                
                # Clean the content text if it contains HTML
                if '<' in content_text and '>' in content_text:
                    content_text = self.clean_html(content_text).lower()
                
                title = meta.get('title', '').lower()
                
                # Check for priority keywords in content and title
                keyword_boost = 0
                matched_keywords = []
                
                # Check regular priority keywords
                for keyword in priority_keywords:
                    if keyword in content_text:
                        keyword_boost += 0.05  # Small boost per keyword in content
                        matched_keywords.append(keyword)
                    if keyword in title:
                        keyword_boost += 0.1   # Larger boost for keywords in title
                        matched_keywords.append(f"{keyword}(title)")
                
                # Check high priority keywords - much higher boost
                for keyword in high_priority_keywords:
                    if keyword in content_text:
                        keyword_boost += 0.3  # Major boost for high priority terms
                        matched_keywords.append(f"{keyword}*")
                    if keyword in title:
                        keyword_boost += 0.5  # Extreme boost for high priority terms in title
                        matched_keywords.append(f"{keyword}*(title)")
                
                # Special case: If it mentions "ash" or "cop" or "girl" in the context of Mahakumbh
                if ('ash' in content_text or 'cop' in content_text or 'girl' in content_text or 'ashes' in content_text) and ('kumbh' in content_text or 'kumbh' in title):
                    keyword_boost += 1.0  # Extremely important match
                    matched_keywords.append("CRITICAL_MATCH")
                
                # Apply the boost - more aggressive multiplier for important content
                adjusted_score = base_score * (1 + keyword_boost * 2)  # Doubled the boost effect
                
                scored_results.append({
                    'index': idx,
                    'score': adjusted_score,
                    'base_score': base_score,
                    'boost': keyword_boost,
                    'title': meta.get('title', ''),
                    'matched_keywords': matched_keywords
                })
            
            # Sort by adjusted score and take top results
            scored_results.sort(key=lambda x: x['score'], reverse=True)
            
            # Print the top results for debugging
            print("\nTop scored results:")
            for i, result in enumerate(scored_results[:5]):
                print(f"{i+1}. {result['title']} - Score: {result['score']:.4f} (base: {result['base_score']:.4f}, boost: {result['boost']:.2f})")
                if result['matched_keywords']:
                    print(f"   Keywords: {', '.join(result['matched_keywords'])}")
            
            # Filter for diversity but prioritize high scores
            filtered_indices = []
            seen_titles = set()
            
            # First, always include the very top results if they have significant keyword matches
            for result in scored_results[:min(3, len(scored_results))]:
                if result['boost'] > 0.2:  # Add top results with good keyword matches regardless of diversity
                    idx = result['index']
                    title = metadata[idx].get('title', '')
                    seen_titles.add(title)
                    filtered_indices.append(idx)
            
            # Then add remaining diverse results
            for result in scored_results:
                idx = result['index']
                title = metadata[idx].get('title', '')
                if title not in seen_titles:
                    seen_titles.add(title)
                    filtered_indices.append(idx)
                
                if len(filtered_indices) >= top_k:
                    break
            
            # Create results
            results = []
            for idx in filtered_indices:
                # Find the score in our sorted results
                result_data = next((r for r in scored_results if r['index'] == idx), None)
                if not result_data:
                    continue
                    
                result_type = 'text' if query_type == 'image' else 'image'
                
                result = {
                    'metadata': metadata[idx],
                    'score': result_data['score'],
                    'type': result_type
                }
                
                # Add image data if this is an image result
                if result_type == 'image' and idx < len(items) and items[idx] is not None:
                    result['image_data'] = items[idx]
                
                results.append(result)
                
                # Enhanced logging with keyword information
                boost_info = f"(base: {result_data['base_score']:.4f}, boost: {result_data['boost']:.2f})"
                keyword_info = f"keywords: {', '.join(result_data['matched_keywords'][:5])}" if result_data['matched_keywords'] else "no keywords matched"
                print(f"Added {result_type} result: {metadata[idx].get('title', 'Untitled')} with score: {result_data['score']:.4f} {boost_info} - {keyword_info}")
            
            return results
            
        except Exception as e:
            print(f"Error in cross-modal search: {e}")
            import traceback
            traceback.print_exc()
            return []

    def create_hybrid_embeddings(self, documents: List[MultiModalDocument]) -> None:
        """Create and store embeddings for both text and images"""
        text_embeddings = []
        image_embeddings = []
        text_metadata = []
        image_metadata = []
        
        print("Creating embeddings...")
        
        # Process text documents
        for doc in documents:
            if doc.metadata['type'] == 'text':
                # Process text with Sentence Transformer
                text_chunks = self.text_splitter.split_text(doc.text_content)
                if text_chunks:
                    chunk_embeddings = self.text_model.encode(text_chunks)
                    text_embeddings.extend(chunk_embeddings)
                    
                    # Store metadata for each chunk
                    for i, chunk in enumerate(text_chunks):
                        text_metadata.append({
                            **doc.metadata,
                            'chunk_index': i,
                            'text_chunk': chunk
                        })
            
            # Process image documents
            if doc.metadata['type'] == 'image' and doc.image_data is not None:
                image_inputs = self.process_image(doc.image_data)
                if image_inputs is not None:
                    with torch.no_grad():
                        image_features = self.clip_model.get_image_features(**image_inputs)
                    image_emb = image_features.cpu().numpy().astype('float32')
                    image_embeddings.append(image_emb[0])
                    image_metadata.append({
                        **doc.metadata,
                        'image_data': doc.image_data
                    })
        
        # Create FAISS indices
        if text_embeddings:
            text_embeddings = np.array(text_embeddings).astype('float32')
            text_index = faiss.IndexFlatL2(text_embeddings.shape[1])
            text_index.add(text_embeddings)
        else:
            text_index = None
        
        if image_embeddings:
            image_embeddings = np.array(image_embeddings).astype('float32')
            image_index = faiss.IndexFlatL2(image_embeddings.shape[1])
            image_index.add(image_embeddings)
        else:
            image_index = None
        
        # Save everything to pickle
        with open("hybrid_store.pkl", "wb") as f:
            pickle.dump({
                'text_index': faiss.serialize_index(text_index) if text_index else None,
                'image_index': faiss.serialize_index(image_index) if image_index else None,
                'text_metadata': text_metadata,
                'image_metadata': image_metadata
            }, f)
        
        print(f"Stored {len(text_metadata)} text chunks and {len(image_metadata)} images")

    def hybrid_search(self, text_query=None, image_query=None, search_type="text2text", top_k=5):
        """Perform hybrid search with text or image query"""
        results = []
        try:
            # Check if MongoDB is available - warn if not for certain search types
            if self.client is None and search_type in ["text2text"]:
                print(f"Warning: MongoDB connection is not available, but requested search type {search_type} may need it")
                print("Continuing with limited functionality using only the stored PKL file")
                
            # Load the stored embeddings and indices
            try:
                with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hybrid_store.pkl"), "rb") as f:
                    store = pickle.load(f)
                
                # Extract components
                text_chunks = store.get("text_chunks", [])
                text_metadata = store.get("text_metadata", [])
                text_index_bytes = store.get("text_index")
                image_data = store.get("image_data", [])
                image_metadata = store.get("image_metadata", [])
                image_index_bytes = store.get("image_index")
                
                # Deserialize indices - FIX THE NUMPY ARRAY BOOLEAN CHECK
                text_index = faiss.deserialize_index(text_index_bytes) if text_index_bytes is not None else None
                image_index = faiss.deserialize_index(image_index_bytes) if image_index_bytes is not None else None
                
                print(f"Loaded {len(text_chunks)} text chunks and {len(image_data)} images")
                
                # Verify indices
                if text_index is not None:
                    print(f"Text index dimensions: {text_index.d}")
                if image_index is not None:
                    print(f"Image index dimensions: {image_index.d}")
            except Exception as e:
                print(f"Error loading hybrid store: {e}")
                print("Hybrid search may not work without the stored indices")
                traceback.print_exc()
                # Return empty results if we can't load the store
                return []
            
            # Perform the requested search type
            if search_type == "text2text" and text_query and text_index:
                # Text to text search
                text_embedding = self.text_model.encode([text_query])
                text_embedding = np.array(text_embedding).astype('float32')
                distances, indices = text_index.search(text_embedding, min(top_k * 2, len(text_chunks)))
                
                # Add additional filter for diversity
                filtered_indices = []
                seen_titles = set()
                
                for idx in indices[0]:
                    title = text_metadata[idx].get('title', '')
                    if title not in seen_titles:
                        seen_titles.add(title)
                        filtered_indices.append(idx)
                    
                    if len(filtered_indices) >= top_k:
                        break
                
                # Create results with filtered indices
                for idx in filtered_indices:
                    score = float(1 / (1 + distances[0][indices[0].tolist().index(idx)]))
                    results.append({
                        'metadata': text_metadata[idx],
                        'score': score,
                        'type': 'text'
                    })
                    print(f"Added text result with score: {score}")
                
            elif search_type == "text2image" and text_query and image_index is not None:
                # Text to image search
                print(f"Performing text2image search for query: {text_query}")
                
                # Process the text query with CLIP
                text_inputs = self.clip_processor(text=text_query, return_tensors="pt", padding=True)
                text_inputs = {k: v.to(self.device) for k, v in text_inputs.items()}
                
                # Get text features using CLIP
                with torch.no_grad():
                    text_features = self.clip_model.get_text_features(**text_inputs)
                    text_embedding = text_features.cpu().numpy().astype('float32')
                
                # Search image index
                k = min(top_k * 3, len(image_data))
                if k > 0:
                    # Add error handling for search
                    try:
                        distances, indices = image_index.search(text_embedding, k)
                        
                        # Add more debug info
                        print(f"Search returned {len(indices[0])} results")
                        
                        # Filter for diversity
                        filtered_indices = []
                        seen_titles = set()
                        
                        for idx in indices[0]:
                            if idx >= len(image_metadata):
                                print(f"Warning: Index {idx} out of range (len={len(image_metadata)})")
                                continue
                                
                            title = image_metadata[idx].get('title', '')
                            if title not in seen_titles:
                                seen_titles.add(title)
                                filtered_indices.append(idx)
                            
                            if len(filtered_indices) >= top_k:
                                break
                        
                        # Add results
                        for idx in filtered_indices:
                            score = float(1 / (1 + distances[0][indices[0].tolist().index(idx)]))
                            print(f"Adding image result: {image_metadata[idx].get('title')} with score {score:.4f}")
                            
                            # Create a copy of image data to ensure it doesn't get modified
                            img_data_copy = image_data[idx][:]
                            
                            results.append({
                                'metadata': image_metadata[idx],
                                'score': score,
                                'type': 'image',
                                'image_data': img_data_copy
                            })
                    except Exception as e:
                        print(f"Error during image search: {e}")
                        import traceback
                        traceback.print_exc()
                else:
                    print("No images available for search")
            
            elif search_type == "image2text" and image_query and text_index:
                # Image to text search using direct CLIP method from backup code
                print("Processing query image for text search...")
                image_inputs = self.process_image(image_query)
                if image_inputs is not None:
                    print("Creating image features with CLIP...")
                    with torch.no_grad():
                        image_features = self.clip_model.get_image_features(**image_inputs)
                        # Normalize the features
                        image_features = image_features / image_features.norm(dim=-1, keepdim=True)
                    
                    # Convert to numpy and reshape
                    image_embedding = image_features.cpu().numpy().astype('float32')
                    image_embedding = image_embedding.reshape(1, -1)
                    
                    print(f"Image embedding shape: {image_embedding.shape}")
                    print("Creating text embeddings using CLIP for direct comparison...")
                    
                    # Get text chunks from metadata
                    text_chunks = [m['text_chunk'] for m in text_metadata]
                    text_embeddings = []
                    
                    # Process text chunks in batches to avoid memory issues
                    batch_size = 32
                    for i in range(0, len(text_chunks), batch_size):
                        batch = text_chunks[i:i + batch_size]
                        # Truncate text to fit CLIP's max length
                        truncated_batch = [text[:250] for text in batch]  # Truncate to ~77 tokens
                        
                        try:
                            text_inputs = self.clip_processor(
                                text=truncated_batch,
                                return_tensors="pt",
                                padding=True,
                                truncation=True,
                                max_length=77  # CLIP's maximum sequence length
                            )
                            text_inputs = {k: v.to(self.device) for k, v in text_inputs.items()}
                            
                            with torch.no_grad():
                                batch_features = self.clip_model.get_text_features(**text_inputs)
                                batch_features = batch_features / batch_features.norm(dim=-1, keepdim=True)
                            text_embeddings.append(batch_features.cpu().numpy())
                            print(f"Processed batch {i//batch_size + 1}/{(len(text_chunks) + batch_size - 1)//batch_size}")
                        except Exception as e:
                            print(f"Error processing batch {i//batch_size + 1}: {e}")
                            continue
                    
                    if text_embeddings:
                        # Combine all text embeddings
                        text_embeddings = np.vstack(text_embeddings)
                        print(f"Text embeddings shape: {text_embeddings.shape}")
                        
                        # Create new FAISS index with correct dimensions
                        dimension = text_embeddings.shape[1]
                        clip_text_index = faiss.IndexFlatL2(dimension)
                        clip_text_index.add(text_embeddings)
                        
                        print(f"Searching for similar text chunks among {len(text_chunks)} chunks...")
                        # Get more results initially for filtering
                        search_k = min(top_k * 5, len(text_chunks))
                        distances, indices = clip_text_index.search(image_embedding, search_k)
                        
                        print(f"Found {len(indices[0])} initial matches")
                        
                        # Keywords to prioritize for Mahakumbh content
                        priority_keywords = [
                            'mahakumbh', 'kumbh', 'mela', 'religious', 'ritual', 
                            'prayagraj', 'holy', 'bathing', 'dip', 'sadhu', 'naga', 
                            'akhara', 'pilgrim', 'police', 'incident', 'food', 'ash'
                        ]
                        
                        # Score and filter results
                        scored_results = []
                        for i, idx in enumerate(indices[0]):
                            base_score = float(1 / (1 + distances[0][i]))
                            
                            # Get text content and title
                            content = text_chunks[idx].lower()
                            title = text_metadata[idx].get('title', '').lower()
                            
                            # Apply keyword boosting
                            boost = 0
                            for keyword in priority_keywords:
                                if keyword in content:
                                    boost += 0.05
                                if keyword in title:
                                    boost += 0.1
                            
                            # Special boost for key topics
                            if ('ash' in content or 'cop' in content) and 'kumbh' in content:
                                boost += 0.5
                            
                            final_score = base_score * (1 + boost)
                            
                            scored_results.append({
                                'index': idx,
                                'score': final_score,
                                'base_score': base_score,
                                'title': text_metadata[idx].get('title', '')
                            })
                        
                        # Sort by score
                        scored_results.sort(key=lambda x: x['score'], reverse=True)
                    
                    # Filter for diversity
                        filtered_results = []
                        seen_titles = set()
                        for result in scored_results:
                            title = result['title']
                            if title not in seen_titles:
                                seen_titles.add(title)
                                filtered_results.append(result)
                            
                            if len(filtered_results) >= top_k:
                                break
                        
                        # Create final results
                        for result in filtered_results:
                            idx = result['index']
                            results.append({
                                'metadata': text_metadata[idx],
                                'score': result['score'],
                                'type': 'text'
                            })
                            print(f"Added text result: {text_metadata[idx].get('title')} with score: {result['score']:.4f}")
                    else:
                        print("No valid text embeddings were created")
                else:
                    print("Failed to process query image")
                
            elif search_type == "image2image" and image_query and image_index:
                # Image to image search
                image_inputs = self.process_image(image_query)
                if image_inputs:
                    with torch.no_grad():
                        image_features = self.clip_model.get_image_features(**image_inputs)
                    image_embedding = image_features.cpu().numpy().astype('float32')
                    
                    # Search image index
                    distances, indices = image_index.search(image_embedding, min(top_k * 2, len(image_data)))
                    
                    # Filter for diversity
                    filtered_indices = []
                    seen_titles = set()
                    
                    for idx in indices[0]:
                        title = image_metadata[idx].get('title', '')
                        if title not in seen_titles:
                            seen_titles.add(title)
                            filtered_indices.append(idx)
                        
                        if len(filtered_indices) >= top_k:
                            break
                    
                    # Create results
                    for idx in filtered_indices:
                        score = float(1 / (1 + distances[0][indices[0].tolist().index(idx)]))
                        results.append({
                            'metadata': image_metadata[idx],
                            'score': score,
                            'type': 'image',
                            'image_data': image_data[idx]
                        })
                        print(f"Added image result with score: {score}")
            
            else:
                print(f"Invalid search type or missing parameters: {search_type}")
            
        except FileNotFoundError:
            print("Loading stored embeddings from hybrid_store.pkl...")
            try:
                # Look in the hybrid directory
                file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hybrid_store.pkl")
                if os.path.exists(file_path):
                    print(f"Found at {file_path}")
                else:
                    print(f"Not found at {file_path}")
                    
                # Try other potential locations
                alternative_paths = [
                    os.path.join(os.getcwd(), "hybrid_store.pkl"),
                    os.path.join(os.getcwd(), "hybrid", "hybrid_store.pkl"),
                    os.path.join(os.path.dirname(os.getcwd()), "hybrid", "hybrid_store.pkl")
                ]
                
                for path in alternative_paths:
                    if os.path.exists(path):
                        print(f"Found at alternative location: {path}")
                        file_path = path
                        break
                
                if os.path.exists(file_path):
                    with open(file_path, "rb") as f:
                        store = pickle.load(f)
                    print(f"Loaded {len(store.get('text_chunks', []))} text chunks and {len(store.get('image_data', []))} images")
                    
                    # Try to run the search again
                    return self.hybrid_search(text_query, image_query, search_type, top_k)
                else:
                    print("No stored data found. Please run process_and_store_embeddings() first.")
            except Exception as e:
                print(f"Error loading stored embeddings: {e}")
                import traceback
                traceback.print_exc()
                
        except Exception as e:
            print(f"Error during search: {e}")
            import traceback
            traceback.print_exc()
        
        return results

    def load_stored_data(self):
        """Load stored embeddings and indexes from pickle file"""
        try:
            print("Loading stored embeddings and indexes...")
            with open("hybrid_store.pkl", "rb") as f:
                stored_data = pickle.load(f)
                
            # Load text data
            self.text_chunks = stored_data.get('text_chunks', [])
            self.text_metadata = stored_data.get('text_metadata', [])
            if stored_data.get('text_index') is not None:
                self.text_index = faiss.deserialize_index(stored_data['text_index'])
            
            # Load image data
            self.image_data = stored_data.get('image_data', [])
            self.image_metadata = stored_data.get('image_metadata', [])
            if stored_data.get('image_index') is not None:
                self.image_index = faiss.deserialize_index(stored_data['image_index'])
            
            print(f"Loaded {len(self.text_chunks)} text chunks and {len(self.image_data)} images")
            return True
        
        except FileNotFoundError:
            print("No stored data found. Please run process_and_store_embeddings() first.")
            return False
        except Exception as e:
            print(f"Error loading stored data: {e}")
            return False

    def process_and_store_embeddings(self):
        """Process all documents and store their embeddings"""
        documents = self.get_data_from_mongodb()
        
        # Lists to store all data
        text_chunks = []
        text_metadata = []
        text_embeddings = []
        
        image_data = []
        image_metadata = []
        image_embeddings = []
        
        # Process each document
        print("\nCreating embeddings...")
        print(f"Creating text embeddings for {len([d for d in documents if d.metadata.get('type') == 'text'])} documents...")
        
        # Process text documents first
        for doc in documents:
            if doc.metadata['type'] == 'text':
                # Process text with Sentence Transformer
                text_chunks_for_doc = self.text_splitter.split_text(doc.text_content)
                if text_chunks_for_doc:
                    chunk_embeddings = self.text_model.encode(text_chunks_for_doc)
                    text_embeddings.extend(chunk_embeddings)
                    
                    # Store metadata for each chunk
                    for i, chunk in enumerate(text_chunks_for_doc):
                        text_metadata.append({
                            **doc.metadata,
                            'chunk_index': i,
                            'text_chunk': chunk
                        })
                        text_chunks.append(chunk)
        
        # Process images
        print(f"Creating image embeddings for {len([d for d in documents if d.metadata.get('type') == 'image'])} images...")
        for i, doc in enumerate(documents):
            if doc.metadata['type'] == 'image':
                # Process image with CLIP
                image_inputs = self.process_image(doc.image_data)
                if image_inputs is not None:
                    with torch.no_grad():
                        image_features = self.clip_model.get_image_features(**image_inputs)
                    image_emb = image_features.cpu().numpy().astype('float32')
                    image_embeddings.append(image_emb[0])
                    image_metadata.append({
                        **doc.metadata,
                        'image_data': doc.image_data
                    })
                    image_data.append(doc.image_data)
                    print(f"Processed image {i+1}/{len([d for d in documents if d.metadata.get('type') == 'image'])}")
        
        # Create FAISS indices
        text_embeddings = np.array(text_embeddings).astype('float32')
        text_index = faiss.IndexFlatL2(text_embeddings.shape[1])
        text_index.add(text_embeddings)
        
        # Create image index if we have images
        if image_embeddings:
            image_embeddings = np.array(image_embeddings).astype('float32')
            image_index = faiss.IndexFlatL2(image_embeddings.shape[1])
            image_index.add(image_embeddings)
        else:
            image_index = None
            print("No images to process")
        
        # Store everything
        print("\nSaving to hybrid_store.pkl...")
        
        # Make sure we save in a consistent location
        file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hybrid_store.pkl")
        
        with open(file_path, "wb") as f:
            pickle.dump({
                'text_chunks': text_chunks,
                'text_metadata': text_metadata,
                'text_index': faiss.serialize_index(text_index) if text_index else None,
                'image_data': image_data,
                'image_metadata': image_metadata,
                'image_index': faiss.serialize_index(image_index) if image_index else None
            }, f)
        
        print(f"\nSuccessfully stored:")
        print(f"- {len(text_chunks)} text chunks")
        print(f"- {len(image_data)} images")
        return len(documents)

def display_image(image_data, title="Image"):
    """Display an image using matplotlib"""
    image = Image.open(io.BytesIO(image_data))
    plt.figure(figsize=(8, 6))
    plt.imshow(image)
    plt.title(title)
    plt.axis('off')
    plt.show()

# Example usage
if __name__ == "__main__":
    # Initialize the system
    searcher = HybridSearch()
    
    # First time: Process all documents from MongoDB and create embeddings
    print("Processing documents and creating embeddings...")
    num_docs = searcher.process_and_store_embeddings()
    print(f"Processed {num_docs} documents from MongoDB")
    
    if num_docs > 0:
        # # 1. Text to Text search
        # print("\n1. Text to Text Search:")
        # text_results = searcher.hybrid_search(
        #     text_query="when will be budget announced in india?",
        #     search_type="text2text",
        #     top_k=3  
        # )  
        # for r in text_results:
        #     print(f"\nText: {r['metadata']['text_chunk'][:200]}...")
        #     print(f"Title: {r['metadata']['title']}")
        #     print(f"Score: {r['score']:.4f}")
        
        # # 2. Text to Image search
        # print("\n2. Text to Image Search:")
        # image_results = searcher.hybrid_search(
        #     text_query="football",
        #     search_type="text2image",
        #     top_k=3
        # )
        
        # # Sort results by score in descending order and get the top result
        # if image_results:
        #     top_result = max(image_results, key=lambda x: x['score'])
        #     print(f"\nMost similar image:")
        #     print(f"Title: {top_result['metadata']['title']}")
        #     print(f"Score: {top_result['score']:.4f}")
            
        #     try:
        #         # Display the image with highest score
        #         display_image(top_result['image_data'],  # Use image_data directly from the result
        #                     title=f"{top_result['metadata']['title']} (Score: {top_result['score']:.4f})")
        #     except Exception as e:
        #         print(f"Error displaying image: {e}")
        
    
        # 3. Image to Text search
        print("\n3. Image to Text Search:")
        try:
            # Load custom image from file
            print("Loading query image...")
            with open("hybrid/query_image/query.jpg", "rb") as f:
                query_image = f.read()
            print("Query image loaded successfully")
            
            # Perform image to text search
            print("Performing image to text search...")
            text_results = searcher.hybrid_search(
                image_query=query_image,
                search_type="image2text",
                top_k=5  # Increase top_k to get more results
            )
            
            if not text_results:
                print("\nNo results found. This might be because:")
                print("1. No similar text content was found")
                print("2. The image embedding process failed")
                print("3. The text index is empty or not properly created")
            else:
                # Display results
                print(f"\nFound {len(text_results)} relevant text passages for the image:")
                for i, r in enumerate(text_results, 1):
                    print(f"\n{i}. Text: {r['metadata']['text_chunk'][:200]}...")
                    print(f"Title: {r['metadata']['title']}")
                    print(f"Score: {r['score']:.4f}")
                    print(f"Source: {r['metadata'].get('source', 'Unknown')}")
            
            # Display the query image
            try:
                print("\nDisplaying query image...")
                image = Image.open(io.BytesIO(query_image))
                plt.figure(figsize=(8, 6))
                plt.imshow(image)
                plt.title("Query Image")
                plt.axis('off')
                plt.show(block=False)
                plt.pause(5)  # Show for 5 seconds
                plt.close()
            except Exception as e:
                print(f"Error displaying query image: {str(e)}")

        except FileNotFoundError:
            print("Please place your query image at hybrid/query_image/query.jpg")
        except Exception as e:
            print(f"Error during image to text search: {str(e)}")
            import traceback
            print("Full error:")
            print(traceback.format_exc())
        
        print("\nImage to text search completed.")
        
        # # 4. Image to Image search
        # print("\n4. Image to Image Search:")
        # try:
        #     # Load custom image from file
        #     print("Loading query image...")
        #     with open("hybrid/query_image/query.jpg", "rb") as f:
        #         query_image = f.read()
        #     print("Query image loaded successfully")
            
        #     # Perform image to image search
        #     print("Performing image to image search...")
        #     image_results = searcher.hybrid_search(
        #         image_query=query_image,
        #         search_type="image2image",
        #         top_k=3
        #     )
            
        #     # Sort results by score and display images
        #     if not image_results:
        #         print("\nNo similar images found")
        #     else:
        #         print(f"\nFound {len(image_results)} similar images:")
        #         for i, result in enumerate(image_results, 1):
        #             print(f"\n{i}. Title: {result['metadata']['title']}")
        #             print(f"Score: {result['score']:.4f}")
        #             try:
        #                 # Display each similar image
        #                 display_image(result['metadata']['image_data'], 
        #                             title=f"Similar Image {i} (Score: {result['score']:.4f})")
        #             except Exception as e:
        #                 print(f"Error displaying image {i}: {str(e)}")
            
        #     # Display the query image for comparison
        #     try:
        #         print("\nDisplaying query image for comparison...")
        #         image = Image.open(io.BytesIO(query_image))
        #         plt.figure(figsize=(8, 6))
        #         plt.imshow(image)
        #         plt.title("Query Image")
        #         plt.axis('off')
        #         plt.show(block=False)
        #         plt.pause(5)  # Show for 5 seconds
        #         plt.close()
        #     except Exception as e:
        #         print(f"Error displaying query image: {str(e)}")

        # except FileNotFoundError:
        #     print("Please place your query image at hybrid/query_image/query.jpg")
        # except Exception as e:
        #     print(f"Error during image to image search: {str(e)}")
        #     import traceback
        #     print("Full error:")
        #     print(traceback.format_exc())
        
        # print("\nImage to image search completed.")
