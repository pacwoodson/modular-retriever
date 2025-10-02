#!/usr/bin/env python3
"""
OpenAI-compatible API server for embeddings generation.
This server implements the OpenAI embeddings API format.
"""

import logging
import os
import time
from typing import List, Dict, Any, Optional
from qdrant_client import models

from fastapi import FastAPI, HTTPException, Request
# from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from lib.inference.embedding_generator import EmbeddingGeneratorFactory
from lib.inference.embedding_models import embeddings_models_local

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="OpenAI-Compatible Embeddings API",
    description="A server that generates embeddings compatible with OpenAI's API format",
    version="1.0.0"
)

# Add CORS middleware
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# Data models
class EmbeddingRequest(BaseModel):
    input: str | List[str] = Field(..., description="Input text to embed")
    model: str = Field(..., description="Model to use for embeddings")
    encoding_format: Optional[str] = Field(default="float", description="Encoding format")
    user: Optional[str] = Field(default=None, description="User identifier")
    dimensions: Optional[int] = Field(default=None, description="Dimensions of the embedding")

class EmbeddingObject(BaseModel):
    object: str = "embedding"
    embedding: List[float] | models.SparseVector
    index: int

class EmbeddingUsage(BaseModel):
    prompt_tokens: int
    total_tokens: int

class EmbeddingResponse(BaseModel):
    object: str = "list"
    data: List[EmbeddingObject]
    model: str
    usage: EmbeddingUsage
    info: str = 'WIP embeddings server. Token usage is not accurate.'
    time: float = 0.0

embedding_generator = EmbeddingGeneratorFactory()

def generate_embeddings(input: list[str], model: str) -> list[list[float]] | list[models.SparseVector]:
    if model not in embeddings_models_local:
        raise HTTPException(status_code=404, detail=f"Model '{model}' not found")
    
    embedding_config = embeddings_models_local[model]

    embeddings = embedding_generator.generate_embeddings(
        input=input,
        embedding_config=embedding_config,
        input_type='query',
        rerank_documents=None
    )

    return embeddings

def count_tokens(text: str) -> int:
    """
    Fake token counting function. Replace with your actual tokenizer.
    """
    return len(text) // 4 + 1

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "ok", "message": "OpenAI-compatible embeddings API server"}

@app.get("/v1/models")
async def list_models():
    """List available models"""

    models = []
    for model in embeddings_models_local.keys():
        models.append({
            "id": model,
            "object": "model",
            "created": 0,
            "owned_by": "modular-retriever",
        })

    return {
        "object": "list",
        "data": models,
    }

@app.post("/v1/embeddings", response_model=EmbeddingResponse)
async def create_embeddings(request: EmbeddingRequest):
    """
    Generate embeddings for input text(s).
    
    This endpoint is compatible with OpenAI's embeddings API format.
    """
    try:
        start_time = time.time()
        
        # Handle single string or list of strings
        if isinstance(request.input, str):
            inputs = [request.input]
            total_tokens = count_tokens(request.input)
        else:
            inputs = request.input
            total_tokens = sum(count_tokens(input) for input in inputs)
        
        if not inputs:
            raise HTTPException(status_code=400, detail="Input cannot be empty")
        
        # Generate embeddings
        embeddings_data = generate_embeddings(inputs, request.model)
        
        embedding_objs = [EmbeddingObject(
            object="embedding",
            embedding=embedding,
            index=i
        ) for i, embedding in enumerate(embeddings_data)]
    
        # Create usage object
        usage = EmbeddingUsage(
            prompt_tokens=total_tokens,
            total_tokens=total_tokens
        )
        
        # Log request
        processing_time = time.time() - start_time

        # Create response
        response = EmbeddingResponse(
            object="list",
            data=embedding_objs,
            model=request.model,
            usage=usage,
            time=processing_time
        )
        
        logger.info(
            f"Generated embeddings for {len(inputs)} input(s) using model '{request.model}' "
            f"in {processing_time:.3f}s, {total_tokens} tokens"
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error generating embeddings: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions and return OpenAI-compatible error format"""
    return {
        "error": {
            "message": exc.detail,
            "type": "invalid_request_error",
            "param": None,
            "code": None
        }
    }

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions and return OpenAI-compatible error format"""
    logger.error(f"Unhandled exception: {str(exc)}")
    return {
        "error": {
            "message": "Internal server error",
            "type": "server_error",
            "param": None,
            "code": None
        }
    }