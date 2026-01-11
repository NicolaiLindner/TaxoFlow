"""Retrieval engine for similarity search and few-shot example selection"""
from typing import List, Dict, Any, Optional, Tuple
import json
from ..db import execute_query, ItemTextModel, ItemModel, ItemGoldLabelModel


def retrieve_similar_examples(
    query_item_text_id: int,
    train_dataset_id: int,
    labelset_id: int,
    embedding_model: str,
    k: int = 8,
    min_similarity: float = 0.65,
    use_only_examples: bool = True,
    example_quality_min: int = 80,
    current_label_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Retrieve similar training examples using vector similarity search
    
    Args:
        query_item_text_id: ItemTextId of the query item
        train_dataset_id: Dataset ID of training data
        labelset_id: LabelSet ID (for filtering by gold labels if current_label_id provided)
        embedding_model: Embedding model name
        k: Number of results to return
        min_similarity: Minimum similarity threshold
        use_only_examples: Only retrieve items with IsExample=1
        example_quality_min: Minimum quality score for examples
        current_label_id: Optional label ID to filter examples (only examples with this gold label)
    
    Returns:
        List of dicts with keys: ItemId, ItemTextId, Similarity, ContentText, LabelCode, etc.
    """
    # Get query embedding
    query_embedding_query = """
        SELECT Vector FROM dbo.Embedding_1536 
        WHERE ItemTextId = ? AND EmbeddingModel = ?
    """
    query_results = execute_query(query_embedding_query, (query_item_text_id, embedding_model))
    if not query_results:
        return []  # Query item has no embedding
    
    # Build candidate pool query
    # Note: We'll fetch more candidates than k, then filter by similarity in Python
    # For production, use SQL Server native vector similarity operators
    base_query = """
        SELECT 
            i.ItemId,
            it.ItemTextId,
            it.ContentText,
            e.Vector,
            COALESCE(l.LabelCode, '') AS LabelCode,
            COALESCE(l.LabelName, '') AS LabelName
        FROM dbo.Item i
        INNER JOIN dbo.ItemText it ON i.ItemId = it.ItemId AND it.TextRole = 'canonical'
        INNER JOIN dbo.Embedding_1536 e ON it.ItemTextId = e.ItemTextId AND e.EmbeddingModel = ?
        LEFT JOIN dbo.ItemGoldLabel igl ON i.ItemId = igl.ItemId
        LEFT JOIN dbo.Label l ON igl.LabelId = l.LabelId
        WHERE i.DatasetId = ?
            AND i.IsActive = 1
            AND e.Vector IS NOT NULL
    """
    
    params = [embedding_model, train_dataset_id]
    
    if use_only_examples:
        base_query += " AND i.IsExample = 1"
        base_query += f" AND i.QualityScore >= {example_quality_min}"
    
    if current_label_id:
        base_query += " AND igl.LabelId = ?"
        params.append(current_label_id)
    
    # SQL Server vector similarity search (cosine distance)
    # Note: SQL Server 2022+ supports VECTOR type with cosine similarity
    # For production with large datasets, use SQL Server's native vector search:
    # ORDER BY Vector <=> @query_vector::VECTOR(1536)
    # But for MVP, we'll compute similarity in Python
    
    # Fetch more candidates than k for filtering
    candidate_query = base_query + f" ORDER BY i.ItemId OFFSET 0 ROWS FETCH NEXT {k * 20} ROWS ONLY"
    params_candidates = tuple(params)
    
    candidates = execute_query(candidate_query, params_candidates)
    
    if not candidates:
        return []
    
    # Get query vector (as list for similarity calculation)
    # Note: In production, you'd do this in SQL, but for MVP we'll do it in Python
    query_vector_str = query_results[0].get("Vector")
    if isinstance(query_vector_str, str):
        query_vector = json.loads(query_vector_str)
    elif hasattr(query_vector_str, '__iter__'):
        query_vector = list(query_vector_str)
    else:
        return []
    
    # Calculate cosine similarities
    import numpy as np
    
    query_vec = np.array(query_vector, dtype=np.float32)
    query_norm = np.linalg.norm(query_vec)
    if query_norm == 0:
        return []
    
    results_with_sim = []
    for candidate in candidates:
        candidate_vector_str = candidate.get("Vector")
        if isinstance(candidate_vector_str, str):
            candidate_vector = json.loads(candidate_vector_str)
        elif hasattr(candidate_vector_str, '__iter__'):
            candidate_vector = list(candidate_vector_str)
        else:
            continue
        
        cand_vec = np.array(candidate_vector, dtype=np.float32)
        cand_norm = np.linalg.norm(cand_vec)
        if cand_norm == 0:
            continue
        
        # Cosine similarity
        similarity = float(np.dot(query_vec, cand_vec) / (query_norm * cand_norm))
        
        if similarity >= min_similarity:
            candidate["Similarity"] = similarity
            results_with_sim.append(candidate)
    
    # Sort by similarity descending
    results_with_sim.sort(key=lambda x: x["Similarity"], reverse=True)
    
    # Return top k
    return results_with_sim[:k]


def get_examples_for_label(
    train_dataset_id: int,
    labelset_id: int,
    label_id: int,
    max_examples: int = 20,
    example_quality_min: int = 80
) -> List[Dict[str, Any]]:
    """
    Get training examples that have a specific gold label
    
    Args:
        train_dataset_id: Training dataset ID
        labelset_id: LabelSet ID
        label_id: Label ID to filter by
        max_examples: Maximum number of examples to return
        example_quality_min: Minimum quality score
    
    Returns:
        List of examples with ContentText and metadata
    """
    query = """
        SELECT TOP (?)
            i.ItemId,
            it.ItemTextId,
            it.ContentText,
            l.LabelCode,
            l.LabelName
        FROM dbo.Item i
        INNER JOIN dbo.ItemText it ON i.ItemId = it.ItemId AND it.TextRole = 'canonical'
        INNER JOIN dbo.ItemGoldLabel igl ON i.ItemId = igl.ItemId
        INNER JOIN dbo.Label l ON igl.LabelId = l.LabelId
        WHERE i.DatasetId = ?
            AND i.IsActive = 1
            AND i.IsExample = 1
            AND i.QualityScore >= ?
            AND igl.LabelId = ?
        ORDER BY i.QualityScore DESC, i.CreatedAt DESC
    """
    
    return execute_query(query, (max_examples, train_dataset_id, example_quality_min, label_id))
