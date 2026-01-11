"""Canonical text builder from field mapping"""
from typing import Dict, Any, List, Optional
from ..config.schemas import TextBuilderConfig, TextBuilderField


def build_canonical_text(data: Dict[str, Any], config: TextBuilderConfig) -> Optional[str]:
    """
    Build canonical text from data dictionary using TextBuilderConfig
    
    Args:
        data: Dictionary with field values
        config: TextBuilderConfig specifying fields and format
    
    Returns:
        Canonical text string, or None if drop_empty=True and result is empty
    """
    parts = []
    
    for field_config in config.fields:
        field_name = field_config.name
        field_value = data.get(field_name)
        
        if field_value is None or (isinstance(field_value, str) and not field_value.strip()):
            if field_config.required:
                if config.drop_empty:
                    return None  # Skip this item
                parts.append(f"{field_name}: [MISSING]")
            continue
        
        # Convert to string
        if not isinstance(field_value, str):
            field_value = str(field_value)
        
        field_value = field_value.strip()
        if not field_value and field_config.required:
            if config.drop_empty:
                return None
            parts.append(f"{field_name}: [EMPTY]")
            continue
        
        # Format based on config
        if config.format == "key_value_lines":
            # Format: "field_name: value"
            part = f"{field_name}: {field_value}"
        elif config.format == "concatenated":
            # Just the value
            part = field_value
        elif config.format == "json":
            # JSON format
            part = f'"{field_name}": "{field_value}"'
        else:
            # Default to key_value_lines
            part = f"{field_name}: {field_value}"
        
        # Apply weight (repeat if > 1)
        if field_config.weight > 1.0:
            repeat_count = int(field_config.weight)
            part_repeated = [part] * repeat_count
            # Add fractional part if any
            if field_config.weight - repeat_count > 0:
                part_repeated.append(part)
            parts.extend(part_repeated)
        else:
            parts.append(part)
        
        # Add field separator if specified
        if field_config.separator:
            parts.append(field_config.separator)
    
    # Join with field separator
    result = config.field_separator.join(parts)
    
    # Truncate if needed
    if len(result) > config.max_chars:
        result = result[:config.max_chars].rsplit('\n', 1)[0]  # Truncate at last newline if possible
    
    # Return None if empty and drop_empty=True
    if not result.strip() and config.drop_empty:
        return None
    
    return result
