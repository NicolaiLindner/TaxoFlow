"""Prompt management and template loading"""
from pathlib import Path
from typing import Optional, List, Dict, Any


DEFAULT_PROMPT_TEMPLATE = """You are a taxonomy classification expert. Your task is to classify the given item into exactly one category from the provided list, or return null if the item does not fit any category.

## Task
Select exactly one label_code from the candidates below that best matches the item description, or return null if none fit.

## Candidate Labels
{candidates}

## Item to Classify
{item_text}

## Examples (Few-shot)
{few_shot_examples}

## Output Format
You must respond with valid JSON only:
{{
    "label_code": "<label_code>|null",
    "confidence": <float 0.0-1.0>
}}

Important:
- label_code must be exactly one of the candidate codes above, or null
- confidence should reflect your certainty (0.0 = completely uncertain, 1.0 = completely certain)
- Return ONLY the JSON object, no additional text
"""


def format_candidates(candidates: List[Dict[str, Any]]) -> str:
    """Format candidate labels for prompt"""
    lines = []
    for candidate in candidates:
        code = candidate.get("LabelCode", "")
        name = candidate.get("LabelName", "")
        lines.append(f"- {code}: {name}")
    return "\n".join(lines) if lines else "(no candidates)"


def format_few_shot_examples(examples: List[Dict[str, Any]], max_examples: int = 8) -> str:
    """Format few-shot examples for prompt"""
    if not examples:
        return "(no examples provided)"
    
    examples_text = []
    for example in examples[:max_examples]:
        content = example.get("ContentText", "")[:500]  # Truncate long texts
        label_code = example.get("LabelCode", "")
        examples_text.append(f"Item: {content}\nLabel: {label_code}")
    
    return "\n\n---\n\n".join(examples_text)


def load_prompt_template(depth: int, prompt_version: str = "v1", prompts_dir: Optional[str | Path] = None) -> str:
    """
    Load prompt template for a specific depth/level
    
    Args:
        depth: Hierarchy depth (1 = root level)
        prompt_version: Prompt version string
        prompts_dir: Directory containing prompt override files
    
    Returns:
        Prompt template string
    """
    if prompts_dir:
        prompts_path = Path(prompts_dir)
        override_file = prompts_path / f"level_{depth}.txt"
        if override_file.exists():
            with open(override_file, 'r', encoding='utf-8') as f:
                return f.read()
        
        # Try versioned override
        versioned_file = prompts_path / f"level_{depth}_v{prompt_version}.txt"
        if versioned_file.exists():
            with open(versioned_file, 'r', encoding='utf-8') as f:
                return f.read()
        
        # Try default override
        default_file = prompts_path / "default.txt"
        if default_file.exists():
            with open(default_file, 'r', encoding='utf-8') as f:
                template = f.read()
                return template.replace("{depth}", str(depth))
    
    return DEFAULT_PROMPT_TEMPLATE


def build_classification_prompt(
    item_text: str,
    candidates: List[Dict[str, Any]],
    few_shot_examples: List[Dict[str, Any]],
    depth: int = 1,
    prompt_version: str = "v1",
    prompts_dir: Optional[str | Path] = None
) -> str:
    """
    Build complete classification prompt
    
    Args:
        item_text: Item text to classify
        candidates: List of candidate labels (dicts with LabelCode, LabelName)
        few_shot_examples: List of few-shot examples (dicts with ContentText, LabelCode)
        depth: Hierarchy depth
        prompt_version: Prompt version
        prompts_dir: Prompts directory for overrides
    
    Returns:
        Complete prompt string
    """
    template = load_prompt_template(depth, prompt_version, prompts_dir)
    
    candidates_str = format_candidates(candidates)
    examples_str = format_few_shot_examples(few_shot_examples)
    
    prompt = template.format(
        candidates=candidates_str,
        item_text=item_text[:2000],  # Truncate very long texts
        few_shot_examples=examples_str
    )
    
    return prompt
