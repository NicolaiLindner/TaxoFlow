"""CSV ingestion for train and test data"""
import pandas as pd
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from ..db import DatasetModel, ItemModel, ItemTextModel, ItemGoldLabelModel, LabelModel
from ..config.schemas import TextBuilderConfig
from .text_builder import build_canonical_text


def ingest_train_csv(
    csv_path: str | Path,
    dataset_id: int,
    labelset_id: int,
    label_column: str,
    text_builder_config: TextBuilderConfig,
    external_key_column: str = "external_key",
    is_example: bool = True,
    quality_score: int = 100
) -> Dict[str, Any]:
    """
    Ingest training CSV file
    
    Args:
        csv_path: Path to CSV file
        dataset_id: Dataset ID
        labelset_id: LabelSet ID for gold labels
        label_column: Column name containing label codes
        text_builder_config: Text builder configuration
        external_key_column: Column name for external key (default: "external_key")
        is_example: Mark items as examples for few-shot (default: True)
        quality_score: Quality score for items (default: 100)
    
    Returns:
        Stats dictionary with counts
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    
    df = pd.read_csv(path, encoding='utf-8', dtype=str)
    
    # Validate required columns
    if external_key_column not in df.columns:
        raise ValueError(f"CSV missing required column: {external_key_column}")
    if label_column not in df.columns:
        raise ValueError(f"CSV missing required column: {label_column}")
    
    # Check text builder fields
    required_fields = {f.name for f in text_builder_config.fields if f.required}
    missing_fields = required_fields - set(df.columns)
    if missing_fields:
        raise ValueError(f"CSV missing required fields for text builder: {', '.join(missing_fields)}")
    
    stats = {
        "total_rows": len(df),
        "items_created": 0,
        "items_skipped": 0,
        "texts_created": 0,
        "labels_created": 0,
        "errors": []
    }
    
    for idx, row in df.iterrows():
        try:
            external_key = str(row[external_key_column]).strip()
            if not external_key:
                stats["items_skipped"] += 1
                stats["errors"].append(f"Row {idx + 1}: Empty external_key")
                continue
            
            # Check if item already exists
            existing_item = ItemModel.get_by_external_key(dataset_id, external_key)
            if existing_item:
                item_id = existing_item["ItemId"]
            else:
                # Convert row to dict for text builder
                row_dict = row.to_dict()
                row_dict = {k: v if pd.notna(v) else "" for k, v in row_dict.items()}
                
                # Build canonical text
                canonical_text = build_canonical_text(row_dict, text_builder_config)
                if not canonical_text:
                    stats["items_skipped"] += 1
                    stats["errors"].append(f"Row {idx + 1}: Empty canonical text")
                    continue
                
                # Create item
                raw_json = json.dumps(row_dict, ensure_ascii=False)
                item_id = ItemModel.create(
                    dataset_id=dataset_id,
                    external_key=external_key,
                    item_type="ARTICLE",
                    is_example=is_example,
                    quality_score=quality_score,
                    raw_json=raw_json
                )
                stats["items_created"] += 1
                
                # Create canonical text
                ItemTextModel.create(
                    item_id=item_id,
                    text_role=text_builder_config.text_role,
                    lang=text_builder_config.lang,
                    content_text=canonical_text,
                    text_version=1
                )
                stats["texts_created"] += 1
            
            # Create gold label
            label_code = str(row[label_column]).strip()
            if label_code:
                label = LabelModel.get_by_code(labelset_id, label_code)
                if not label:
                    stats["errors"].append(f"Row {idx + 1}: Label code '{label_code}' not found in LabelSet")
                    continue
                
                # Check if gold label already exists
                # (We'll skip duplicate gold labels for now - could update if needed)
                label_id = label["LabelId"]
                ItemGoldLabelModel.create(
                    item_id=item_id,
                    label_id=label_id,
                    source="import",
                    confidence=1.0
                )
                stats["labels_created"] += 1
        
        except Exception as e:
            stats["items_skipped"] += 1
            stats["errors"].append(f"Row {idx + 1}: {str(e)}")
    
    return stats


def ingest_test_csv(
    csv_path: str | Path,
    dataset_id: int,
    text_builder_config: TextBuilderConfig,
    external_key_column: str = "external_key",
    has_labels: bool = False,
    label_column: Optional[str] = None,
    labelset_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Ingest test CSV file
    
    Args:
        csv_path: Path to CSV file
        dataset_id: Dataset ID
        text_builder_config: Text builder configuration
        external_key_column: Column name for external key
        has_labels: Whether CSV contains label column (for evaluation)
        label_column: Column name containing label codes (if has_labels=True)
        labelset_id: LabelSet ID (if has_labels=True)
    
    Returns:
        Stats dictionary
    """
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    
    df = pd.read_csv(path, encoding='utf-8', dtype=str)
    
    if external_key_column not in df.columns:
        raise ValueError(f"CSV missing required column: {external_key_column}")
    
    if has_labels:
        if not label_column:
            raise ValueError("label_column required when has_labels=True")
        if not labelset_id:
            raise ValueError("labelset_id required when has_labels=True")
        if label_column not in df.columns:
            raise ValueError(f"CSV missing label column: {label_column}")
    
    required_fields = {f.name for f in text_builder_config.fields if f.required}
    missing_fields = required_fields - set(df.columns)
    if missing_fields:
        raise ValueError(f"CSV missing required fields: {', '.join(missing_fields)}")
    
    stats = {
        "total_rows": len(df),
        "items_created": 0,
        "items_skipped": 0,
        "texts_created": 0,
        "gold_labels_created": 0,
        "errors": []
    }
    
    for idx, row in df.iterrows():
        try:
            external_key = str(row[external_key_column]).strip()
            if not external_key:
                stats["items_skipped"] += 1
                continue
            
            # Check if exists
            existing_item = ItemModel.get_by_external_key(dataset_id, external_key)
            if existing_item:
                item_id = existing_item["ItemId"]
            else:
                row_dict = row.to_dict()
                row_dict = {k: v if pd.notna(v) else "" for k, v in row_dict.items()}
                
                canonical_text = build_canonical_text(row_dict, text_builder_config)
                if not canonical_text:
                    stats["items_skipped"] += 1
                    continue
                
                raw_json = json.dumps(row_dict, ensure_ascii=False)
                item_id = ItemModel.create(
                    dataset_id=dataset_id,
                    external_key=external_key,
                    item_type="ARTICLE",
                    is_example=False,  # Test items are not examples
                    quality_score=0,
                    raw_json=raw_json
                )
                stats["items_created"] += 1
                
                ItemTextModel.create(
                    item_id=item_id,
                    text_role=text_builder_config.text_role,
                    lang=text_builder_config.lang,
                    content_text=canonical_text,
                    text_version=1
                )
                stats["texts_created"] += 1
            
            # Optionally create gold labels for evaluation
            if has_labels and label_column:
                label_code = str(row[label_column]).strip()
                if label_code:
                    label = LabelModel.get_by_code(labelset_id, label_code)
                    if label:
                        ItemGoldLabelModel.create(
                            item_id=item_id,
                            label_id=label["LabelId"],
                            source="import",
                            confidence=1.0
                        )
                        stats["gold_labels_created"] += 1
        
        except Exception as e:
            stats["items_skipped"] += 1
            stats["errors"].append(f"Row {idx + 1}: {str(e)}")
    
    return stats
