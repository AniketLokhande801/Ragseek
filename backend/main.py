from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from services.process import search_similar_chunks, get_answer_from_chunks
from pydantic import BaseModel
import uvicorn

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Your React frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QuestionRequest(BaseModel):
    question: str

@app.post("/api/ask")
async def get_answer(request: QuestionRequest):
    try:
        # Get similar chunks for the question
        similar_chunks = search_similar_chunks(request.question)
        
        # Get answer from chunks
        answer_data = get_answer_from_chunks(request.question, similar_chunks)
        
        return {
            "answer": answer_data["answer"],
            "confidence": answer_data["confidence"],
            "source_title": answer_data["source_title"],
            "source_url": answer_data["source_url"],
            "relevant_chunks": [
                {
                    "text": chunk["chunk"],
                    "source": chunk["metadata"]["title"],
                    "url": chunk["metadata"]["source_url"]
                }
                for chunk in similar_chunks[:2]  # Return top 2 relevant chunks
            ]
        }
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    try:
        uvicorn.run("app:app", host="0.0.0.0", port=8000, log_level="info")
    except KeyboardInterrupt:
        print("Server gracefully stopped")
    except Exception as e:
        print(f"Error starting server: {e}")
