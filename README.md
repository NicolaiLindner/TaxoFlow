# TaxoFlow - Taxonomy Classifier MVP

Hierarchical taxonomy classification system with RAG few-shot learning, fast/deep model escalation, and full prediction logging.

## Features

- **Hierarchical Classification**: Multi-level taxonomy traversal (n levels deep, theoretically unlimited)
- **RAG Few-shot**: Similarity-based example retrieval from training data
- **Fast → Deep Escalation**: Confidence-based model switching (GPT-4o-mini → GPT-4o/GPT-5)
- **Full Logging**: PredictionRun and Prediction table tracking with complete metadata
- **Text Builder**: Configurable canonical text construction from multiple fields with weights
- **Reproducible Runs**: Complete metadata logging (models, prompts, retrieval params, tenant/dataset keys)
- **Prompt Overrides**: Level-specific prompt templates with versioning support
- **NULL Handling**: Explicit support for "unknown" classifications
- **Output Contract**: Structured output with LabelCode, LabelPath, Depth, Confidence

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment:
```bash
cp .env.example .env
# Edit .env with your database and OpenAI credentials
```

See [QUICKSTART.md](QUICKSTART.md) for detailed step-by-step instructions.

Quick workflow:
1. Import taxonomy: `python scripts/import_taxonomy.py --taxonomy taxonomy.json --tenant GLOBAL --dataset food_train_v1 --labelset food_category_v1`
2. Ingest training: `python scripts/ingest_train.py --csv train.csv --config configs/text_builder_food.json --tenant GLOBAL --dataset food_train_v1 --labelset food_category_v1 --label-column label_code`
3. Generate embeddings: `python scripts/generate_embeddings.py --tenant GLOBAL --dataset food_train_v1`
4. Run classification: `python scripts/classify.py --config configs/run_config_food.json`

## Project Structure

```
taxonomy_classifier/
├── src/
│   ├── db/              # Database connection and models
│   ├── config/          # Configuration schemas and loading
│   ├── taxonomy/        # Taxonomy import and validation
│   ├── ingestion/       # CSV ingestion and text building
│   ├── embeddings/      # Embedding generation
│   ├── retrieval/       # Similarity search and few-shot
│   ├── classification/  # Hierarchical classification logic
│   └── evaluation/      # Evaluation metrics
├── scripts/             # CLI scripts
├── configs/             # Configuration files
├── prompts/             # Prompt templates
└── tests/               # Unit tests
```
