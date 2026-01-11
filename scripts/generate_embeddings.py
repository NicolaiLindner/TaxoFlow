#!/usr/bin/env python3
"""Generate embeddings for items"""
import argparse
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db import TenantModel, DatasetModel
from src.embeddings.generator import batch_generate_embeddings


def main():
    parser = argparse.ArgumentParser(description="Generate embeddings for items")
    parser.add_argument("--tenant", required=True, help="Tenant key")
    parser.add_argument("--dataset", required=True, help="Dataset key")
    parser.add_argument("--model", default="text-embedding-3-small", help="Embedding model name")
    parser.add_argument("--text-role", default="canonical", help="TextRole to process")
    parser.add_argument("--batch-size", type=int, default=100, help="Batch size")
    parser.add_argument("--skip-existing", action="store_true", default=True, help="Skip items that already have embeddings")
    
    args = parser.parse_args()
    
    # Get dataset
    tenant = TenantModel.get_by_key(args.tenant)
    if not tenant:
        print(f"Error: Tenant '{args.tenant}' not found", file=sys.stderr)
        sys.exit(1)
    
    dataset = DatasetModel.get_by_key(tenant["TenantId"], args.dataset)
    if not dataset:
        print(f"Error: Dataset '{args.dataset}' not found", file=sys.stderr)
        sys.exit(1)
    
    # Generate embeddings
    print(f"Generating embeddings for dataset {args.dataset} with model {args.model}...")
    stats = batch_generate_embeddings(
        dataset_id=dataset["DatasetId"],
        text_role=args.text_role,
        embedding_model=args.model,
        batch_size=args.batch_size,
        skip_existing=args.skip_existing
    )
    
    print("\nEmbedding generation complete!")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
