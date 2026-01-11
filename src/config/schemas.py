"""Configuration schemas for Text Builder and Run Config"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


class TextBuilderField(BaseModel):
    """Field definition for text builder"""
    name: str
    weight: float = Field(default=1.0, ge=0.1, le=10.0)
    required: bool = Field(default=False)
    separator: Optional[str] = Field(default=None, description="Separator after field (default: newline)")


class TextBuilderConfig(BaseModel):
    """Text Builder Configuration"""
    text_role: str = Field(default="canonical", description="TextRole value in ItemText")
    lang: str = Field(default="de-DE", pattern=r"^[a-z]{2}-[A-Z]{2}$")
    fields: List[TextBuilderField]
    format: str = Field(default="key_value_lines", pattern="^(key_value_lines|concatenated|json)$")
    max_chars: int = Field(default=6000, ge=100, le=50000)
    drop_empty: bool = Field(default=True)
    field_separator: str = Field(default="\n", description="Separator between fields")
    
    @field_validator('fields')
    def validate_fields_not_empty(cls, v):
        if not v:
            raise ValueError("fields list cannot be empty")
        return v


class EscalationConfig(BaseModel):
    """Fast → Deep escalation configuration"""
    enabled: bool = Field(default=True)
    confidence_threshold: float = Field(default=0.70, ge=0.0, le=1.0)
    ambiguity_margin: float = Field(default=0.05, ge=0.0, le=0.5, description="Max diff between top-2 for ambiguity")
    min_children_for_deep: int = Field(default=8, ge=2)
    weak_retrieval_threshold: float = Field(default=0.65, ge=0.0, le=1.0)


class RunConfig(BaseModel):
    """Complete Run Configuration"""
    tenant_key: str
    train_dataset_key: str
    test_dataset_key: str
    labelset_key: str
    
    embedding_model: str = Field(default="text-embedding-3-small")
    embedding_dims: int = Field(default=1536, ge=128, le=8192)
    
    retrieval_k: int = Field(default=8, ge=1, le=100)
    retrieval_min_similarity: float = Field(default=0.65, ge=0.0, le=1.0)
    retrieval_use_only_examples: bool = Field(default=True)
    example_quality_min: int = Field(default=80, ge=0, le=100)
    
    llm_fast: str = Field(default="gpt-4o-mini")
    llm_deep: str = Field(default="gpt-4o")
    escalation: EscalationConfig = Field(default_factory=EscalationConfig)
    
    prompt_version: str = Field(default="v1")
    max_depth: int = Field(default=50, ge=1, le=200)
    allow_null: bool = Field(default=True)
    max_candidates_per_level: int = Field(default=80, ge=2, le=500, description="Auto-escalate if children count exceeds this")
    
    text_builder_config: Optional[TextBuilderConfig] = Field(default=None, description="Override text builder if test data needs different config")

