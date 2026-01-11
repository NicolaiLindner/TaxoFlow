#!/usr/bin/env python3
"""Import taxonomy from JSON file"""
import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db import TenantModel, DatasetModel, LabelSetModel
from src.taxonomy import import_taxonomy


def main():
    parser = argparse.ArgumentParser(description="Import taxonomy from JSON")
    parser.add_argument("--taxonomy", required=True, help="Path to taxonomy.json file")
    parser.add_argument("--tenant", required=True, help="Tenant key")
    parser.add_argument("--dataset", required=True, help="Dataset key")
    parser.add_argument("--labelset", required=True, help="LabelSet key")
    parser.add_argument("--labelset-name", help="LabelSet name (defaults to labelset key)")
    parser.add_argument("--tenant-name", help="Tenant name (defaults to tenant key)")
    parser.add_argument("--dataset-name", help="Dataset name (defaults to dataset key)")
    
    args = parser.parse_args()
    
    # Get or create tenant
    tenant = TenantModel.get_by_key(args.tenant)
    if not tenant:
        tenant_name = args.tenant_name or args.tenant
        tenant_id = TenantModel.create(args.tenant, tenant_name)
        print(f"Created tenant: {args.tenant} (ID: {tenant_id})")
    else:
        tenant_id = tenant["TenantId"]
        print(f"Using existing tenant: {args.tenant} (ID: {tenant_id})")
    
    # Get or create dataset
    dataset = DatasetModel.get_by_key(tenant_id, args.dataset)
    if not dataset:
        dataset_name = args.dataset_name or args.dataset
        dataset_id = DatasetModel.create(tenant_id, args.dataset, dataset_name)
        print(f"Created dataset: {args.dataset} (ID: {dataset_id})")
    else:
        dataset_id = dataset["DatasetId"]
        print(f"Using existing dataset: {args.dataset} (ID: {dataset_id})")
    
    # Get or create labelset
    labelset = LabelSetModel.get_by_key(dataset_id, args.labelset)
    if not labelset:
        labelset_name = args.labelset_name or args.labelset
        labelset_id = LabelSetModel.create(dataset_id, args.labelset, labelset_name, "hierarchical")
        print(f"Created labelset: {args.labelset} (ID: {labelset_id})")
    else:
        labelset_id = labelset["LabelSetId"]
        print(f"Using existing labelset: {args.labelset} (ID: {labelset_id})")
        print("WARNING: Labelset already exists. Labels will be added to existing labelset.")
    
    # Import taxonomy
    print(f"\nImporting taxonomy from {args.taxonomy}...")
    try:
        code_to_id = import_taxonomy(args.taxonomy, labelset_id)
        print(f"Successfully imported {len(code_to_id)} labels")
    except Exception as e:
        print(f"Error importing taxonomy: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
