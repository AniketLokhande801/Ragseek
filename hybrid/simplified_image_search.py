import torch
from PIL import Image
import io
import os
import pickle
import faiss
import numpy as np
from transformers import CLIPProcessor, CLIPModel

class SimplifiedImageSearch:
    def __init__(self):
        # Initialize CLIP model and processor
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(self.device)
        self.clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
        
        # Path to hybrid store
        self.store_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hybrid_store.pkl")
    
    def search_image(self, image_bytes, top_k=3):
        """Simplified image search using only the image index"""
        try:
            # Check if file exists
            if not os.path.exists(self.store_path):
                print(f"Error: Store file not found at {self.store_path}")
                return []
                
            # Load only what we need from the store
            with open(self.store_path, "rb") as f:
                stored_data = pickle.load(f)
                image_index = faiss.deserialize_index(stored_data['image_index']) if stored_data.get('image_index') is not None else None
                image_metadata = stored_data['image_metadata']
            
            if not image_index:
                print("No image index available")
                return []
                
            # Process the query image
            try:
                # Resize image to reduce memory usage
                image = Image.open(io.BytesIO(image_bytes))
                max_size = 512
                if max(image.size) > max_size:
                    ratio = max_size / max(image.size)
                    new_size = (int(image.size[0] * ratio), int(image.size[1] * ratio))
                    image = image.resize(new_size, Image.LANCZOS)
                
                # Process image
                inputs = self.clip_processor(images=image, return_tensors="pt", padding=True)
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                # Get embedding
                with torch.no_grad():
                    image_features = self.clip_model.get_image_features(**inputs)
                    
                image_embedding = image_features.cpu().numpy().reshape(1, -1).astype('float32')
                
                # Search in index
                distances, indices = image_index.search(image_embedding, top_k)
                
                # Format results
                results = []
                for i, idx in enumerate(indices[0]):
                    results.append({
                        'metadata': image_metadata[idx],
                        'score': float(1 / (1 + distances[0][i])),
                        'type': 'image'
                    })
                    
                return results
                
            except Exception as e:
                print(f"Error processing query image: {e}")
                return []
                
        except Exception as e:
            print(f"Error in image search: {e}")
            return [] 