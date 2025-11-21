import torch
from PIL import Image
from transformers import CLIPProcessor, CLIPModel
import os
import faiss
import numpy as np
import pickle
from typing import List, Dict, Union

class ImageSimilaritySearch:
    def __init__(self, images_dir: str):
        self.images_dir = images_dir
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(self.device)
        self.processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
        
    def load_and_process_image(self, image_path: str) -> torch.Tensor:
        """Load and process a single image"""
        image = Image.open(image_path)
        inputs = self.processor(images=image, return_tensors="pt", padding=True)
        return inputs.to(self.device)
    
    def create_image_embeddings(self) -> None:
        """Create and store embeddings for all images in the directory"""
        image_files = [f for f in os.listdir(self.images_dir) 
                      if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        
        embeddings = []
        metadata = []
        
        for img_file in image_files:
            img_path = os.path.join(self.images_dir, img_file)
            inputs = self.load_and_process_image(img_path)
            
            # Get image embeddings
            with torch.no_grad():
                image_features = self.model.get_image_features(**inputs)
                
            # Normalize embeddings
            image_embeddings = image_features.cpu().numpy().astype('float32')
            image_embeddings = image_embeddings / np.linalg.norm(image_embeddings, axis=1, keepdims=True)
            
            embeddings.append(image_embeddings[0])
            metadata.append({
                'file_name': img_file,
                'full_path': img_path
            })
        
        # Create FAISS index
        dimension = embeddings[0].shape[0]
        index = faiss.IndexFlatIP(dimension)  # Using Inner Product for normalized vectors
        embeddings_array = np.array(embeddings).astype('float32')
        index.add(embeddings_array)
        
        # Save everything to pickle
        with open("image_store.pkl", "wb") as f:
            pickle.dump({
                'faiss_index': faiss.serialize_index(index),
                'metadata': metadata
            }, f)
        
        print(f"Processed and stored embeddings for {len(image_files)} images")
    
    def load_stored_data(self):
        """Load stored index and metadata"""
        with open("image_store.pkl", "rb") as f:
            stored_data = pickle.load(f)
            index = faiss.deserialize_index(stored_data['faiss_index'])
            metadata = stored_data['metadata']
        return index, metadata
    
    def search_by_text(self, text_query: str, top_k: int = 3) -> List[Dict]:
        """Search for images using a text query"""
        # Process text query
        inputs = self.processor(text=text_query, return_tensors="pt", padding=True)
        inputs = inputs.to(self.device)
        
        # Get text embeddings
        with torch.no_grad():
            text_features = self.model.get_text_features(**inputs)
        
        # Normalize embeddings
        text_embeddings = text_features.cpu().numpy().astype('float32')
        text_embeddings = text_embeddings / np.linalg.norm(text_embeddings, axis=1, keepdims=True)
        
        # Load index and search
        index, metadata = self.load_stored_data()
        scores, indices = index.search(text_embeddings, top_k)
        
        # Return results
        results = []
        for i, idx in enumerate(indices[0]):
            results.append({
                'file_name': metadata[idx]['file_name'],
                'full_path': metadata[idx]['full_path'],
                'similarity_score': float(scores[0][i])
            })
        
        return results
    
    def search_by_image(self, query_image_path: str, top_k: int = 3) -> List[Dict]:
        """Search for similar images using an image query"""
        # Process query image
        inputs = self.load_and_process_image(query_image_path)
        
        # Get image embeddings
        with torch.no_grad():
            image_features = self.model.get_image_features(**inputs)
        
        # Normalize embeddings
        image_embeddings = image_features.cpu().numpy().astype('float32')
        image_embeddings = image_embeddings / np.linalg.norm(image_embeddings, axis=1, keepdims=True)
        
        # Load index and search
        index, metadata = self.load_stored_data()
        scores, indices = index.search(image_embeddings, top_k)
        
        # Return results
        results = []
        for i, idx in enumerate(indices[0]):
            results.append({
                'file_name': metadata[idx]['file_name'],
                'full_path': metadata[idx]['full_path'],
                'similarity_score': float(scores[0][i])
            })
        
        return results

# Example test with specific images:
test_dir = "backend/test_images"
# Assuming you have these images:
# test_images/person1.jpg - a person standing
# test_images/person2.jpg - another person standing

# 1. First run will create embeddings
image_search = ImageSimilaritySearch(test_dir)
image_search.create_image_embeddings()

# 2. Search by text
results = image_search.search_by_text("children running on grass")
print("\nText Search Results:")
for r in results:
    print(f"Found: {r['file_name']} (Score: {r['similarity_score']:.4f})")

# 3. Search by image
results = image_search.search_by_image("backend/testdog.jpg")
print("\nImage Search Results:")
for r in results:
    print(f"Found: {r['file_name']} (Score: {r['similarity_score']:.4f})")
