#!/usr/bin/env python3
"""Ingest training CSV data"""
import argparse
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db import TenantModel, DatasetModel, LabelSetModel
from src.config import load_text_builder_config
from src.ingestion.csv_loader import ingest_train_csv


def main():
    parser = argparse.ArgumentParser(description="Ingest training CSV")
    parser.add_argument("--csv", required=True, help="Path to training CSV file")
    parser.add_argument("--config", required=True, help="Path to text builder config JSON")
    parser.add_argument("--tenant", required=True, help="Tenant key")
    parser.add_argument("--dataset", required=True, help="Dataset key")
    parser.add_argument("--labelset", required=True, help="LabelSet key")
    parser.add_argument("--label-column", required=True, help="CSV column name containing label codes")
    parser.add_argument("--external-key-column", default="external_key", help="CSV column name for external key")
    parser.add_argument("--quality-score", type=int, default=100, help="Quality score for items (0-100)")
    
    args = parser.parse_args()
    
    # Load config
    text_builder_config = load_text_builder_config(args.config)
    
    # Get tenant/dataset/labelset
    tenant = TenantModel.get_by_key(args.tenant)
    if not tenant:
        print(f"Error: Tenant '{args.tenant}' not found", file=sys.stderr)
        sys.exit(1)
    
    dataset = DatasetModel.get_by_key(tenant["TenantId"], args.dataset)
    if not dataset:
        print(f"Error: Dataset '{args.dataset}' not found", file=sys.stderr)
        sys.exit(1)
    
    labelset = LabelSetModel.get_by_key(dataset["DatasetId"], args.labelset)
    if not labelset:
        print(f"Error: LabelSet '{args.labelset}' not found", file=sys.stderr)
        sys.exit(1)
    
    # Ingest
    print(f"Ingesting training data from {args.csv}...")
    stats = ingest_train_csv(
        csv_path=args.csv,
        dataset_id=dataset["DatasetId"],
        labelset_id=labelset["LabelSetId"],
        label_column=args.label_column,
        text_builder_config=text_builder_config,
        external_key_column=args.external_key_column,
        is_example=True,
        quality_score=args.quality_score
    )
    
    print("\nIngestion complete!")
    print(json.dumps(stats, indent=2))
    
    if stats["errors"]:
        print(f"\nWarnings: {len(stats['errors'])} errors occurred")


if __name__ == "__main__":
    main()
