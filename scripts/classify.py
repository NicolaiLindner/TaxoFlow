#!/usr/bin/env python3
"""Run hierarchical classification on test dataset"""
import argparse
import sys
import json
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db import TenantModel, DatasetModel, LabelSetModel, PredictionRunModel, PredictionModel, ItemModel, execute_query
from src.config import load_run_config
from src.classification import classify_hierarchical


def main():
    parser = argparse.ArgumentParser(description="Run classification on test dataset")
    parser.add_argument("--config", required=True, help="Path to run config JSON")
    parser.add_argument("--run-key", help="Run key (defaults to auto-generated)")
    parser.add_argument("--prompts-dir", help="Directory containing prompt overrides")
    parser.add_argument("--limit", type=int, help="Limit number of items to process (for testing)")
    parser.add_argument("--dry-run", action="store_true", help="Don't save predictions, just test")
    
    args = parser.parse_args()
    
    # Load config
    config = load_run_config(args.config)
    
    # Get datasets and labelset
    tenant = TenantModel.get_by_key(config.tenant_key)
    if not tenant:
        print(f"Error: Tenant '{config.tenant_key}' not found", file=sys.stderr)
        sys.exit(1)
    
    train_dataset = DatasetModel.get_by_key(tenant["TenantId"], config.train_dataset_key)
    if not train_dataset:
        print(f"Error: Train dataset '{config.train_dataset_key}' not found", file=sys.stderr)
        sys.exit(1)
    
    test_dataset = DatasetModel.get_by_key(tenant["TenantId"], config.test_dataset_key)
    if not test_dataset:
        print(f"Error: Test dataset '{config.test_dataset_key}' not found", file=sys.stderr)
        sys.exit(1)
    
    labelset = LabelSetModel.get_by_key(test_dataset["DatasetId"], config.labelset_key)
    if not labelset:
        # Try train dataset
        labelset = LabelSetModel.get_by_key(train_dataset["DatasetId"], config.labelset_key)
        if not labelset:
            print(f"Error: LabelSet '{config.labelset_key}' not found", file=sys.stderr)
            sys.exit(1)
    
    # Create prediction run
    run_key = args.run_key or f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    if not args.dry_run:
        run_id = PredictionRunModel.create(
            dataset_id=test_dataset["DatasetId"],
            run_key=run_key,
            llm_model=f"{config.llm_fast}+{config.llm_deep}",  # Store both models
            prompt_version=config.prompt_version
        )
        print(f"Created PredictionRun: {run_key} (ID: {run_id})")
    else:
        run_id = None
        print(f"DRY RUN - Would create PredictionRun: {run_key}")
    
    # Get test items
    if args.limit:
        query = """
            SELECT DISTINCT i.ItemId
            FROM dbo.Item i
            INNER JOIN dbo.ItemText it ON i.ItemId = it.ItemId AND it.TextRole = 'canonical'
            WHERE i.DatasetId = ? AND i.IsActive = 1
            ORDER BY i.ItemId
            OFFSET 0 ROWS FETCH NEXT ? ROWS ONLY
        """
        test_items = execute_query(query, (test_dataset["DatasetId"], args.limit))
    else:
        query = """
            SELECT DISTINCT i.ItemId
            FROM dbo.Item i
            INNER JOIN dbo.ItemText it ON i.ItemId = it.ItemId AND it.TextRole = 'canonical'
            WHERE i.DatasetId = ? AND i.IsActive = 1
            ORDER BY i.ItemId
        """
        test_items = execute_query(query, (test_dataset["DatasetId"],))
    
    print(f"\nProcessing {len(test_items)} test items...")
    
    stats = {
        "total": len(test_items),
        "processed": 0,
        "errors": 0,
        "with_null": 0,
        "error_details": []
    }
    
    for item_result in test_items:
        item_id = item_result["ItemId"]
        try:
            # Classify
            result = classify_hierarchical(
                item_id=item_id,
                labelset_id=labelset["LabelSetId"],
                train_dataset_id=train_dataset["DatasetId"],
                config=config,
                prompts_dir=args.prompts_dir
            )
            
            # Extract retrieved examples from trace
            retrieved_examples = []
            retrieved_meta = {}
            if result["trace"]:
                first_trace = result["trace"][0]
                retrieved_examples = [ex["item_id"] for ex in first_trace.get("retrieved_examples", [])]
                retrieved_meta = {
                    "similarities": [ex["similarity"] for ex in first_trace.get("retrieved_examples", [])]
                }
            
            # Save prediction
            if not args.dry_run:
                PredictionModel.create(
                    run_id=run_id,
                    item_id=item_id,
                    labelset_id=labelset["LabelSetId"],
                    predicted_label_id=result["final"].get("label_id"),
                    score=result["final"].get("confidence"),
                    retrieved_example_item_ids=retrieved_examples,
                    retrieved_meta=retrieved_meta
                )
            
            if result["final"]["label_code"] is None:
                stats["with_null"] += 1
            
            stats["processed"] += 1
            
            # Print progress
            if stats["processed"] % 10 == 0:
                print(f"Processed {stats['processed']}/{stats['total']} items...")
        
        except Exception as e:
            stats["errors"] += 1
            stats["error_details"].append(f"ItemId {item_id}: {str(e)}")
            print(f"Error processing ItemId {item_id}: {e}", file=sys.stderr)
    
    print(f"\nClassification complete!")
    print(json.dumps(stats, indent=2))
    
    if not args.dry_run:
        print(f"\nPredictions saved to run: {run_key} (RunId: {run_id})")


if __name__ == "__main__":
    main()
