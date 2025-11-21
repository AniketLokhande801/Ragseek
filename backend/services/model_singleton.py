import os
import torch
from transformers import CLIPProcessor, CLIPModel
from transformers import pipeline
from sentence_transformers import SentenceTransformer

# Set model cache directory
models_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
os.environ['TRANSFORMERS_CACHE'] = models_dir
os.environ['HF_HOME'] = models_dir
os.environ['HF_DATASETS_CACHE'] = os.path.join(models_dir, "datasets")
os.environ['TORCH_HOME'] = os.path.join(models_dir, "torch")

# Global variables to hold models
_models = None

def initialize_models():
    """Initialize all models only once"""
    global _models
    
    if _models is not None:
        return _models
        
    print("Initializing models (this may take a moment)...")
    
    try:
        # Set device
        device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # Load SentenceTransformer for text embeddings
        print("Loading SentenceTransformer model...")
        text_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Load CLIP model for multi-modal embeddings
        print("Loading CLIP model...")
        clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
        clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
        
        # Load QA pipeline for question answering
        print("Loading QA pipeline...")
        qa_pipeline = pipeline("question-answering", model="deepset/roberta-base-squad2", device=device)
        
        print(f"Device set to use {device}")
        
        _models = {
            "text_model": text_model,
            "clip_model": clip_model,
            "clip_processor": clip_processor,
            "qa_pipeline": qa_pipeline,
            "device": device
        }
        
        print("All models loaded successfully!")
        return _models
        
    except Exception as e:
        print(f"Error initializing models: {e}")
        import traceback
        traceback.print_exc()
        raise

def get_models():
    """Get the initialized models"""
    global _models
    
    if _models is None:
        _models = initialize_models()
        
    return _models 