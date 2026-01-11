"""Taxonomy import from JSON to database"""
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from ..db import LabelSetModel, LabelModel


def build_label_path(label: Dict[str, Any], label_map: Dict[str, Dict[str, Any]], separator: str = " > ") -> str:
    """Build full path string for a label (e.g., "Software > Security > Kaspersky")"""
    parts = []
    current = label
    
    # Traverse up the tree
    visited = set()  # Cycle detection
    while current:
        code = current.get("code")
        if code in visited:
            break  # Cycle detected
        visited.add(code)
        
        name = current.get("name", code)
        parts.insert(0, name)
        
        parent_code = current.get("parent")
        if parent_code and parent_code in label_map:
            current = label_map[parent_code]
        else:
            break
    
    return separator.join(parts)


def calculate_depth(label: Dict[str, Any], label_map: Dict[str, Dict[str, Any]]) -> int:
    """Calculate depth of a label (root = 1)"""
    depth = 1
    current = label
    visited = set()
    
    while current:
        parent_code = current.get("parent")
        if not parent_code or parent_code not in label_map:
            break
        
        if parent_code in visited:
            break  # Cycle
        
        visited.add(parent_code)
        current = label_map[parent_code]
        depth += 1
    
    return depth


def validate_taxonomy(taxonomy_data: Dict[str, Any]) -> List[str]:
    """Validate taxonomy structure, return list of errors (empty if valid)"""
    errors = []
    
    if not isinstance(taxonomy_data, dict):
        errors.append("Taxonomy must be a JSON object")
        return errors
    
    # Check for cycles
    label_map = {}
    if "labels" in taxonomy_data:
        labels = taxonomy_data["labels"]
        if not isinstance(labels, list):
            errors.append("'labels' must be an array")
            return errors
        
        for label in labels:
            if not isinstance(label, dict):
                errors.append("Each label must be an object")
                continue
            
            code = label.get("code")
            if not code:
                errors.append("Label missing 'code' field")
                continue
            
            if code in label_map:
                errors.append(f"Duplicate label code: {code}")
            else:
                label_map[code] = label
        
        # Check for parent references
        for code, label in label_map.items():
            parent_code = label.get("parent")
            if parent_code and parent_code not in label_map:
                errors.append(f"Label '{code}' references non-existent parent '{parent_code}'")
        
        # Check for cycles (follow parent chain from each label upward)
        for start_code, start_label in label_map.items():
            visited = set()
            current_label = start_label
            path = []  # Track path for better error messages
            
            # Follow parent chain upward until we reach root or find a cycle
            while current_label:
                current_code = current_label.get("code")
                
                # If we've seen this code before in the current path, it's a cycle
                if current_code in visited:
                    # Only report cycle if we're not at the starting point
                    if len(visited) > 1:  # More than just the start node
                        path_str = " -> ".join([start_code] + [l for l in path if l != current_code] + [current_code])
                        errors.append(f"Cycle detected: {path_str}")
                    break
                
                visited.add(current_code)
                path.append(current_code)
                
                # Move to parent
                parent_code = current_label.get("parent")
                if not parent_code or parent_code not in label_map:
                    break  # Reached root or invalid parent
                
                current_label = label_map[parent_code]
    
    return errors


def import_taxonomy(
    taxonomy_path: str | Path,
    labelset_id: int,
    labelset_name: Optional[str] = None,
    structure_type: str = "hierarchical"
) -> Dict[str, int]:
    """
    Import taxonomy from JSON file to database
    
    Expected JSON format:
    {
        "labels": [
            {
                "code": "FOOD.FRUIT",
                "name": "Fruit",
                "parent": null  // or "FOOD"
            },
            ...
        ]
    }
    
    Returns: Dict mapping label_code -> label_id
    """
    path = Path(taxonomy_path)
    if not path.exists():
        raise FileNotFoundError(f"Taxonomy file not found: {taxonomy_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        taxonomy_data = json.load(f)
    
    # Validate
    errors = validate_taxonomy(taxonomy_data)
    if errors:
        raise ValueError(f"Taxonomy validation failed:\n" + "\n".join(errors))
    
    labels = taxonomy_data.get("labels", [])
    if not labels:
        raise ValueError("Taxonomy contains no labels")
    
    # Build label map
    label_map = {label["code"]: label for label in labels}
    code_to_id = {}
    
    # First pass: create all labels (need to handle parent references)
    # Strategy: create root labels first, then children
    
    # Find root labels (no parent or parent not in labels)
    roots = [label for label in labels if not label.get("parent") or label.get("parent") not in label_map]
    children = {label["code"]: label for label in labels if label.get("parent") in label_map}
    
    # Create root labels
    for label in roots:
        code = label["code"]
        name = label.get("name", code)
        label_path = name
        depth = 1
        
        label_id = LabelModel.create(
            labelset_id=labelset_id,
            label_code=code,
            label_name=name,
            parent_label_id=None,
            label_path=label_path,
            depth=depth
        )
        code_to_id[code] = label_id
    
    # Second pass: create children (iteratively until all are created)
    remaining = dict(children)
    max_iterations = 100  # Safety limit
    iteration = 0
    
    while remaining and iteration < max_iterations:
        iteration += 1
        created_this_iteration = []
        
        for code, label in list(remaining.items()):
            parent_code = label.get("parent")
            if parent_code not in code_to_id:
                continue  # Parent not created yet, skip for now
            
            name = label.get("name", code)
            parent_id = code_to_id[parent_code]
            
            # Build path and depth
            parent_label = LabelModel.get_by_id(parent_id)
            if parent_label:
                parent_path = parent_label.get("LabelPath", "")
                label_path = f"{parent_path} > {name}" if parent_path else name
                depth = (parent_label.get("Depth") or 1) + 1
            else:
                label_path = name
                depth = 2
            
            label_id = LabelModel.create(
                labelset_id=labelset_id,
                label_code=code,
                label_name=name,
                parent_label_id=parent_id,
                label_path=label_path,
                depth=depth
            )
            code_to_id[code] = label_id
            created_this_iteration.append(code)
        
        # Remove created labels from remaining
        for code in created_this_iteration:
            del remaining[code]
        
        if not created_this_iteration:
            # No progress made - likely missing parents
            missing_parents = set()
            for code, label in remaining.items():
                parent_code = label.get("parent")
                if parent_code and parent_code not in code_to_id:
                    missing_parents.add(parent_code)
            if missing_parents:
                raise ValueError(f"Cannot create labels with missing parents: {', '.join(missing_parents)}")
    
    if remaining:
        raise ValueError(f"Failed to create all labels. Remaining: {list(remaining.keys())}")
    
    return code_to_id
