"""Embedding generation using OpenAI API"""
from typing import List, Dict, Any, Optional
from openai import OpenAI
from ..config.settings import settings
from ..db import ItemTextModel, EmbeddingModel, execute_query
from ..db.models import ItemModel, DatasetModel


def generate_embedding(text: str, model: str = "text-embedding-3-small") -> List[float]:
    """Generate embedding for a single text"""
    client = OpenAI(api_key=settings.openai_api_key)
    
    response = client.embeddings.create(
        model=model,
        input=text
    )
    
    return response.data[0].embedding


def batch_generate_embeddings(
    dataset_id: int,
    text_role: str = "canonical",
    embedding_model: str = "text-embedding-3-small",
    batch_size: int = 100,
    skip_existing: bool = True
) -> Dict[str, Any]:
    """
    Generate embeddings for all ItemText with specified role in dataset
    
    Args:
        dataset_id: Dataset ID
        text_role: TextRole to process (default: "canonical")
        embedding_model: OpenAI embedding model name
        batch_size: Batch size for processing
        skip_existing: Skip items that already have embeddings for this model
    
    Returns:
        Stats dictionary
    """
    client = OpenAI(api_key=settings.openai_api_key)
    
    # Query for ItemText that need embeddings
    query = """
        SELECT it.ItemTextId, it.ContentText
        FROM dbo.ItemText it
        INNER JOIN dbo.Item i ON it.ItemId = i.ItemId
        WHERE i.DatasetId = ? AND it.TextRole = ?
    """
    
    if skip_existing:
        query += """
            AND NOT EXISTS (
                SELECT 1 FROM dbo.Embedding_1536 e
                WHERE e.ItemTextId = it.ItemTextId AND e.EmbeddingModel = ?
            )
        """
        params = (dataset_id, text_role, embedding_model)
    else:
        params = (dataset_id, text_role)
    
    results = execute_query(query, params)
    
    stats = {
        "total": len(results),
        "processed": 0,
        "errors": 0,
        "error_details": []
    }
    
    # Process in batches
    for i in range(0, len(results), batch_size):
        batch = results[i:i + batch_size]
        
        try:
            texts = [row["ContentText"] for row in batch]
            item_text_ids = [row["ItemTextId"] for row in batch]
            
            # Generate embeddings
            response = client.embeddings.create(
                model=embedding_model,
                input=texts
            )
            
            # Store embeddings
            for idx, embedding_data in enumerate(response.data):
                try:
                    item_text_id = item_text_ids[idx]
                    vector = embedding_data.embedding
                    
                    # Store in database
                    EmbeddingModel.upsert(item_text_id, embedding_model, vector)
                    stats["processed"] += 1
                except Exception as e:
                    stats["errors"] += 1
                    stats["error_details"].append(f"ItemTextId {item_text_ids[idx]}: {str(e)}")
        
        except Exception as e:
            stats["errors"] += len(batch)
            stats["error_details"].append(f"Batch {i//batch_size + 1}: {str(e)}")
    
    return stats
