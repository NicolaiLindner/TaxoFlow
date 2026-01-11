"""Hierarchical classification logic with Fast → Deep escalation"""
import json
import re
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from openai import OpenAI
from ..config.settings import settings
from ..config.schemas import RunConfig
from ..db import LabelModel, ItemTextModel
from ..retrieval import retrieve_similar_examples
from .prompts import build_classification_prompt


def parse_llm_response(response_text: str, candidate_codes: List[str]) -> Tuple[Optional[str], float]:
    """
    Parse LLM response and extract label_code and confidence
    
    Args:
        response_text: Raw LLM response
        candidate_codes: List of valid candidate label codes (for validation)
    
    Returns:
        Tuple of (label_code or None, confidence 0.0-1.0)
    """
    # Try to extract JSON from response
    json_match = re.search(r'\{[^}]*"label_code"[^}]*\}', response_text, re.IGNORECASE)
    if json_match:
        try:
            parsed = json.loads(json_match.group())
            label_code = parsed.get("label_code")
            confidence = float(parsed.get("confidence", 0.5))
            
            # Validate label_code
            if label_code and label_code != "null":
                label_code = str(label_code).strip()
                if label_code not in candidate_codes:
                    # Invalid code
                    return None, 0.0
                return label_code, max(0.0, min(1.0, confidence))
            else:
                return None, max(0.0, min(1.0, confidence))
        except (json.JSONDecodeError, ValueError, TypeError):
            pass
    
    # Fallback: try to find label_code in text
    for code in candidate_codes:
        if code.lower() in response_text.lower():
            return code, 0.5  # Low confidence for fallback
    
    return None, 0.0


def classify_with_llm(
    prompt: str,
    model: str,
    temperature: float = 0.0
) -> str:
    """Call LLM with prompt and return response"""
    client = OpenAI(api_key=settings.openai_api_key)
    
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a taxonomy classification expert. Always respond with valid JSON only."},
            {"role": "user", "content": prompt}
        ],
        temperature=temperature,
        response_format={"type": "json_object"}  # Force JSON output
    )
    
    return response.choices[0].message.content


def get_logprobs_confidence(response) -> float:
    """Extract confidence from logprobs if available (for GPT-4o-mini with logprobs)"""
    # Note: OpenAI API may provide logprobs in certain models
    # For now, we'll rely on the model's confidence output
    # In future, can use logprobs if available
    return 0.8  # Default if logprobs not available


def should_escalate(
    confidence: float,
    candidates_count: int,
    top_retrieval_similarity: float,
    config: RunConfig
) -> bool:
    """Determine if we should escalate to deep model"""
    if not config.escalation.enabled:
        return False
    
    # Low confidence
    if confidence < config.escalation.confidence_threshold:
        return True
    
    # Too many candidates (confusing)
    if candidates_count >= config.escalation.min_children_for_deep:
        if confidence < 0.85:  # Not very confident with many options
            return True
    
    # Weak retrieval
    if top_retrieval_similarity < config.escalation.weak_retrieval_threshold:
        return True
    
    return False


def classify_hierarchical(
    item_id: int,
    labelset_id: int,
    train_dataset_id: int,
    config: RunConfig,
    prompts_dir: Optional[str | Path] = None
) -> Dict[str, Any]:
    """
    Perform hierarchical classification for a single item
    
    Args:
        item_id: Item ID to classify
        labelset_id: LabelSet ID
        train_dataset_id: Training dataset ID for retrieval
        config: Run configuration
        prompts_dir: Optional prompts directory
    
    Returns:
        Dictionary with classification result:
        {
            "final": {
                "label_code": str | None,
                "label_id": int | None,
                "label_path": str | None,
                "depth": int | None,
                "confidence": float
            },
            "trace": [
                {
                    "depth": int,
                    "candidates": List[str],
                    "chosen_label_code": str | None,
                    "confidence": float,
                    "model_used": str,
                    "retrieved_examples": List[Dict]
                }
            ],
            "meta": {...}
        }
    """
    # Get item and canonical text (verify item exists)
    from ..db.connection import execute_query
    item_query = "SELECT ItemId FROM dbo.Item WHERE ItemId = ?"
    item_check = execute_query(item_query, (item_id,))
    if not item_check:
        raise ValueError(f"Item {item_id} not found")
    
    # Determine language from config or default
    lang = "de-DE"
    if config.text_builder_config and hasattr(config.text_builder_config, 'lang'):
        lang = config.text_builder_config.lang
    
    item_text_obj = ItemTextModel.get_by_item_role(item_id, "canonical", lang)
    if not item_text_obj:
        raise ValueError(f"Item {item_id} has no canonical text")
    
    item_text = item_text_obj["ContentText"]
    item_text_id = item_text_obj["ItemTextId"]
    
    result = {
        "final": {
            "label_code": None,
            "label_id": None,
            "label_path": None,
            "depth": None,
            "confidence": 0.0
        },
        "trace": [],
        "meta": {
            "embedding_model": config.embedding_model,
            "llm_fast": config.llm_fast,
            "llm_deep": config.llm_deep,
            "prompt_version": config.prompt_version,
            "retrieval_k": config.retrieval_k
        }
    }
    
    # Start at root level
    current_parent_id = None
    depth = 1
    
    while depth <= config.max_depth:
        # Get candidate labels (children of current parent, or root if parent is None)
        if current_parent_id is None:
            candidates = LabelModel.get_root_labels(labelset_id)
        else:
            candidates = LabelModel.get_children(current_parent_id)
        
        if not candidates:
            # Leaf reached
            break
        
        candidate_codes = [c["LabelCode"] for c in candidates]
        
        # Check if too many candidates (might need pre-filtering or deep model)
        if len(candidates) > config.max_candidates_per_level:
            # Too many candidates - return NULL or use deep model
            result["final"]["label_code"] = None
            result["final"]["confidence"] = 0.0
            break
        
        # Retrieve similar examples
        retrieved = retrieve_similar_examples(
            query_item_text_id=item_text_id,
            train_dataset_id=train_dataset_id,
            labelset_id=labelset_id,
            embedding_model=config.embedding_model,
            k=config.retrieval_k,
            min_similarity=config.retrieval_min_similarity,
            use_only_examples=config.retrieval_use_only_examples,
            example_quality_min=config.example_quality_min,
            current_label_id=current_parent_id
        )
        
        top_similarity = retrieved[0]["Similarity"] if retrieved else 0.0
        
        # Build prompt
        prompt = build_classification_prompt(
            item_text=item_text,
            candidates=candidates,
            few_shot_examples=retrieved,
            depth=depth,
            prompt_version=config.prompt_version,
            prompts_dir=prompts_dir
        )
        
        # Classify with fast model
        model_used = config.llm_fast
        try:
            response = classify_with_llm(prompt, model_used, temperature=0.0)
            label_code, confidence = parse_llm_response(response, candidate_codes)
        except Exception as e:
            label_code, confidence = None, 0.0
        
        # Check if escalation needed
        if should_escalate(confidence, len(candidates), top_similarity, config):
            # Escalate to deep model
            try:
                deep_response = classify_with_llm(prompt, config.llm_deep, temperature=0.1)
                label_code_deep, confidence_deep = parse_llm_response(deep_response, candidate_codes)
                if confidence_deep > confidence:
                    label_code = label_code_deep
                    confidence = confidence_deep
                    model_used = config.llm_deep
            except Exception:
                pass  # Keep fast model result
        
        # Record trace
        trace_entry = {
            "depth": depth,
            "candidates": candidate_codes,
            "chosen_label_code": label_code,
            "confidence": confidence,
            "model_used": model_used,
            "retrieved_examples": [
                {
                    "item_id": r["ItemId"],
                    "similarity": r["Similarity"]
                }
                for r in retrieved[:5]  # Store top 5
            ]
        }
        result["trace"].append(trace_entry)
        
        # Check for NULL or stop
        if label_code is None:
            if config.allow_null:
                break  # Stop classification
            else:
                # Try to continue with most likely candidate (not ideal, but option)
                break
        
        # Find chosen label
        chosen_label = None
        for cand in candidates:
            if cand["LabelCode"] == label_code:
                chosen_label = cand
                break
        
        if not chosen_label:
            break  # Invalid label code
        
        # Update final result
        result["final"]["label_code"] = label_code
        result["final"]["label_id"] = chosen_label["LabelId"]
        result["final"]["label_path"] = chosen_label.get("LabelPath", label_code)
        result["final"]["depth"] = depth
        result["final"]["confidence"] = confidence
        
        # Move to next level
        current_parent_id = chosen_label["LabelId"]
        depth += 1
    
    return result


# Fix: Add missing import and method
