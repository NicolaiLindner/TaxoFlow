# Implementation Notes

## SQL Server VECTOR Type

SQL Server 2022+ supports the VECTOR type. For pyodbc inserts, the vector should be provided as a JSON array string format: `[0.1, 0.2, ...]`.

The current implementation passes the vector as a JSON array string. If you encounter issues, you may need to:
1. Use a stored procedure
2. Use raw SQL with proper formatting
3. Use SQLAlchemy with custom type handlers

## Retrieval Optimization

The current retrieval implementation computes cosine similarity in Python after fetching candidates. For production with large datasets, consider:
1. Using SQL Server's native vector similarity operators (`<=>`, `cosine_distance`)
2. Implementing pre-filtering at the database level
3. Using vector indexes for faster searches

## Model Names

The configuration uses:
- `gpt-4o-mini` as the fast model
- `gpt-4o` as the deep model

Update these in your `.env` or run config based on available models. For GPT-5, use `gpt-5` or `gpt-5.2-thinking` when available.

## Confidence from Logprobs

The current implementation relies on the model's JSON output for confidence. To use logprobs for GPT-4o-mini:
1. Enable `logprobs` in the OpenAI API call
2. Extract confidence from token probabilities
3. Update `get_logprobs_confidence()` in `classifier.py`

## Next Steps

1. Test with actual data
2. Tune retrieval parameters (k, min_similarity)
3. Implement evaluation metrics if test data is labeled
4. Add error handling and retries
5. Optimize database queries and vector operations
