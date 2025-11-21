import os
import sys
from transformers import CLIPProcessor, CLIPModel
from sentence_transformers import SentenceTransformer
from transformers import pipeline

# Set model cache directory in your project
models_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
os.makedirs(models_dir, exist_ok=True)

# Set the cache directory environment variables
os.environ['TRANSFORMERS_CACHE'] = models_dir
os.environ['HF_HOME'] = models_dir
os.environ['HF_DATASETS_CACHE'] = os.path.join(models_dir, "datasets")
os.environ['TORCH_HOME'] = os.path.join(models_dir, "torch")

print(f"Models will be stored in: {models_dir}")

def download_models():
    """Download all required models to the local cache"""
    print("Downloading models - this may take a while but only needs to be done once...")
    
    # Download CLIP model
    print("\n1. Downloading CLIP model...")
    clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
    clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    
    # Download SentenceTransformer model
    print("\n2. Downloading SentenceTransformer model...")
    text_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    # Download QA pipeline model
    print("\n3. Downloading QA pipeline model...")
    qa_pipeline = pipeline("question-answering", model="deepset/roberta-base-squad2")
    
    print("\nAll models successfully downloaded and cached locally!")
    print(f"Future runs will use these cached models from: {models_dir}")
    return True

if __name__ == "__main__":
    download_models() 