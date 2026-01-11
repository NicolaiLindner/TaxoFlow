#!/usr/bin/env python3
"""Ingest test CSV data"""
import argparse
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db import TenantModel, DatasetModel, LabelSetModel
from src.config import load_text_builder_config
from src.ingestion.csv_loader import ingest_test_csv


def main():
    parser = argparse.ArgumentParser(description="Ingest test CSV")
    parser.add_argument("--csv", required=True, help="Path to test CSV file")
    parser.add_argument("--config", required=True, help="Path to text builder config JSON")
    parser.add_argument("--tenant", required=True, help="Tenant key")
    parser.add_argument("--dataset", required=True, help="Dataset key")
    parser.add_argument("--external-key-column", default="external_key", help="CSV column name for external key")
    parser.add_argument("--has-labels", action="store_true", help="CSV contains label column (for evaluation)")
    parser.add_argument("--labelset", help="LabelSet key (required if --has-labels)")
    parser.add_argument("--label-column", help="CSV column name containing label codes (required if --has-labels)")
    
    args = parser.parse_args()
    
    # Validate
    if args.has_labels:
        if not args.labelset:
            print("Error: --labelset required when --has-labels is set", file=sys.stderr)
            sys.exit(1)
        if not args.label_column:
            print("Error: --label-column required when --has-labels is set", file=sys.stderr)
            sys.exit(1)
    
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
    
    labelset_id = None
    if args.has_labels:
        labelset = LabelSetModel.get_by_key(dataset["DatasetId"], args.labelset)
        if not labelset:
            print(f"Error: LabelSet '{args.labelset}' not found", file=sys.stderr)
            sys.exit(1)
        labelset_id = labelset["LabelSetId"]
    
    # Ingest
    print(f"Ingesting test data from {args.csv}...")
    stats = ingest_test_csv(
        csv_path=args.csv,
        dataset_id=dataset["DatasetId"],
        text_builder_config=text_builder_config,
        external_key_column=args.external_key_column,
        has_labels=args.has_labels,
        label_column=args.label_column if args.has_labels else None,
        labelset_id=labelset_id
    )
    
    print("\nIngestion complete!")
    print(json.dumps(stats, indent=2))
    
    if stats["errors"]:
        print(f"\nWarnings: {len(stats['errors'])} errors occurred")


if __name__ == "__main__":
    main()
