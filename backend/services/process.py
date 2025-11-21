from pymongo import MongoClient
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import pickle
from transformers import AutoModelForQuestionAnswering, AutoTokenizer, pipeline
from services.model_singleton import get_models
import os
import requests
import ssl

# Initialize MongoDB connection with proper SSL configuration
try:
    client = MongoClient(
        "mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/",
        ssl=True,
        ssl_cert_reqs=ssl.CERT_NONE,
        connectTimeoutMS=5000,
        serverSelectionTimeoutMS=5000,
        tlsAllowInvalidCertificates=True
    )
    # Test connection
    client.admin.command('ping')
    print("MongoDB connection successful in process.py")
    db = client.rag_database
    print(f"Connected to collections: {db.list_collection_names()}")
except Exception as e:
    print(f"Warning: MongoDB connection failed in process.py: {e}")
    print("Continuing with limited functionality - only vector store operations will work")
    client = None
    db = None

def get_from_db():
    # Get all documents from collection and combine into a dictionary with numbered keys
    documents = db.rss_coll.find({}, {'_id': 0})  # Exclude _id field
    combined_dict = {}
    for i, doc in enumerate(documents, 1):  # Start enumeration from 1
        combined_dict[f"record_{i}"] = doc
    return combined_dict

def process_and_store_embeddings():
    # Get data from MongoDB
    content_from_db = get_from_db()
    
    # Initialize text splitter
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )
    
    # Initialize sentence transformer model
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    # Process each document
    chunks = []
    chunk_metadata = []
    
    for record_id, record in content_from_db.items():
        if 'content' in record:
            # Split content into chunks
            text_chunks = text_splitter.split_text(record['content'])
            
            # Store chunks and their metadata
            chunks.extend(text_chunks)
            chunk_metadata.extend([{
                'record_id': record_id,
                'chunk_index': i,
                'source_url': record.get('link', ''),
                'title': record.get('title', '')
            } for i in range(len(text_chunks))])
    
    # Create embeddings
    embeddings = model.encode(chunks)
    
    # Convert to float32 for FAISS
    embeddings = np.array(embeddings).astype('float32')
    
    # Initialize FAISS index
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    
    # Add vectors to FAISS index
    index.add(embeddings)
    
    # Save FAISS index using pickle
    with open("vector_store.pkl", "wb") as f:
        pickle.dump({
            'faiss_index': faiss.serialize_index(index),
            'chunks': chunks,
            'metadata': chunk_metadata
        }, f)
    
    return {
        'num_chunks': len(chunks),
        'chunks': chunks,
        'metadata': chunk_metadata
    }

# To load the index later, you can use:
def load_vector_store():
    with open("vector_store.pkl", "rb") as f:
        stored_data = pickle.load(f)
        index = faiss.deserialize_index(stored_data['faiss_index'])
        chunks = stored_data['chunks']
        metadata = stored_data['metadata']
    return index, chunks, metadata

def search_similar_chunks(query, top_k=3):
    # Get models instead of initializing them
    models = get_models()
    text_model = models["text_model"]
    
    # Load the stored vectors and metadata
    index, chunks, metadata = load_vector_store()
    
    # Create embedding for the query
    query_embedding = text_model.encode([query])
    query_embedding = np.array(query_embedding).astype('float32')
    
    # Search in FAISS index
    distances, indices = index.search(query_embedding, top_k)
    
    # Get results with their metadata
    results = []
    for i, idx in enumerate(indices[0]):
        results.append({
            'chunk': chunks[idx],
            'metadata': metadata[idx],
            'distance': float(distances[0][i])  # Convert numpy float to Python float
        })
    
    return results

def get_answer_from_chunks(question, chunks):
    # Get models instead of initializing them
    models = get_models()
    qa_pipeline = models["qa_pipeline"]
    
    # Find best answer among the chunks
    best_answer = None
    best_score = 0
    best_chunk_metadata = None
    
    for chunk_data in chunks:
        context = chunk_data['chunk']
        result = qa_pipeline(
            question=question,
            context=context
        )
        
        if result['score'] > best_score:
            best_score = result['score']
            best_answer = result['answer']
            best_chunk_metadata = chunk_data['metadata']
    
    return {
        'answer': best_answer,
        'confidence': best_score,
        'source_title': best_chunk_metadata['title'],
        'source_url': best_chunk_metadata['source_url']
    }

# Only run this code if the script is executed directly (not imported)
if __name__ == "__main__":
    result = process_and_store_embeddings()
    print(f"Processed {result['num_chunks']} chunks and stored their embeddings in vector_store.pkl")

    # When you want to search:
    query = "when will sitharaman present the budget?"
    similar_chunks = search_similar_chunks(query)
    answer_data = get_answer_from_chunks(query, similar_chunks)

    # Original similar chunks still available if needed
    print("\nRelevant chunks found:")
    for result in similar_chunks:
        print(f"\nChunk: {result['chunk']}")
        print(f"Source: {result['metadata']['title']}")
        print(f"URL: {result['metadata']['source_url']}")
        print(f"Similarity Distance: {result['distance']}")

    print("\nQuestion:", query)
    print(f"Answer: {answer_data['answer']}")
    print(f"Confidence: {answer_data['confidence']:.2%}")
    print(f"Source: {answer_data['source_title']}")
    print(f"URL: {answer_data['source_url']}")





