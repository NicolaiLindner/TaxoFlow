# Quick Start Guide

## Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your database credentials and OpenAI API key
```

3. **Ensure SQL Server database is set up:**
   - Run the SQL schema creation script (CREATE TABLE statements from your requirements)
   - Ensure SQL Server 2022+ with VECTOR type support
   - Or modify vector storage if using older SQL Server

## Step-by-Step Workflow

### 1. Import Taxonomy

Create a `taxonomy.json` file:
```json
{
  "labels": [
    {
      "code": "FOOD",
      "name": "Food",
      "parent": null
    },
    {
      "code": "FOOD.FRUIT",
      "name": "Fruit",
      "parent": "FOOD"
    },
    {
      "code": "FOOD.VEGETABLE",
      "name": "Vegetable",
      "parent": "FOOD"
    }
  ]
}
```

Import:
```bash
python scripts/import_taxonomy.py \
  --taxonomy taxonomy.json \
  --tenant GLOBAL \
  --dataset food_train_v1 \
  --labelset food_category_v1
```

### 2. Create Text Builder Config

Create `configs/text_builder_food.json`:
```json
{
  "text_role": "canonical",
  "lang": "de-DE",
  "fields": [
    {"name": "title", "weight": 2.0, "required": true},
    {"name": "description", "weight": 1.0, "required": false},
    {"name": "brand", "weight": 1.0, "required": false}
  ],
  "format": "key_value_lines",
  "max_chars": 6000,
  "drop_empty": true
}
```

### 3. Ingest Training Data

Training CSV should have:
- `external_key`: Unique identifier
- Label column (e.g., `label_code`): Label code matching taxonomy
- Fields specified in text builder config

```bash
python scripts/ingest_train.py \
  --csv train.csv \
  --config configs/text_builder_food.json \
  --tenant GLOBAL \
  --dataset food_train_v1 \
  --labelset food_category_v1 \
  --label-column label_code
```

### 4. Generate Embeddings

```bash
python scripts/generate_embeddings.py \
  --tenant GLOBAL \
  --dataset food_train_v1 \
  --model text-embedding-3-small
```

### 5. Ingest Test Data (Optional)

Same CSV format, but without labels (or with labels for evaluation):
```bash
python scripts/ingest_test.py \
  --csv test.csv \
  --config configs/text_builder_food.json \
  --tenant GLOBAL \
  --dataset food_test_v1
```

Generate embeddings for test data too:
```bash
python scripts/generate_embeddings.py \
  --tenant GLOBAL \
  --dataset food_test_v1 \
  --model text-embedding-3-small
```

### 6. Create Run Config

Create `configs/run_config_food.json`:
```json
{
  "tenant_key": "GLOBAL",
  "train_dataset_key": "food_train_v1",
  "test_dataset_key": "food_test_v1",
  "labelset_key": "food_category_v1",
  "embedding_model": "text-embedding-3-small",
  "llm_fast": "gpt-4o-mini",
  "llm_deep": "gpt-4o",
  "retrieval_k": 8,
  "prompt_version": "v1"
}
```

### 7. Run Classification

```bash
python scripts/classify.py \
  --config configs/run_config_food.json \
  --run-key my_run_2026-01-11
```

## Custom Prompts

Create prompt overrides in `prompts/`:
- `default.txt`: Default template for all levels
- `level_1.txt`: Override for level 1
- `level_2.txt`: Override for level 2
- etc.

## Output

Predictions are stored in:
- `PredictionRun`: Run metadata
- `Prediction`: Individual predictions with:
  - `PredictedLabelId`: Final label (or NULL)
  - `Score`: Confidence (0.0-1.0)
  - `RetrievedExampleItemIds`: JSON array of few-shot example IDs
  - `RetrievedMeta`: JSON with similarity scores

## Troubleshooting

1. **SQL Server VECTOR type errors:**
   - Ensure SQL Server 2022+ 
   - Or modify `EmbeddingModel.upsert()` to use NVARCHAR(MAX) with JSON

2. **Embedding generation slow:**
   - Reduce `--batch-size` 
   - Check OpenAI API rate limits

3. **Classification errors:**
   - Check that embeddings exist for both train and test data
   - Verify label codes in taxonomy match training data
   - Check prompt templates are valid

4. **Retrieval returns no results:**
   - Lower `retrieval_min_similarity` in run config
   - Ensure train data has embeddings
   - Check that examples have gold labels
