"""Configuration file loading"""
import json
from pathlib import Path
from typing import Optional
from .schemas import TextBuilderConfig, RunConfig


def load_text_builder_config(config_path: str | Path) -> TextBuilderConfig:
    """Load Text Builder configuration from JSON file"""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Text builder config not found: {config_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return TextBuilderConfig(**data)


def load_run_config(config_path: str | Path) -> RunConfig:
    """Load Run configuration from JSON file"""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Run config not found: {config_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return RunConfig(**data)
