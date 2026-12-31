# Evaluation Notes — LetsGoOut AI v1.0

Run the official offline checks with:

```bash
python -m scripts.evaluate --output artifacts/recommendation_evaluation.json
python -m scripts.evaluate_knowledge --output artifacts/knowledge_evaluation.json
python -m pytest -q
```

The six recommendation scenarios evaluate explicit, deterministic rules: respecting the budget, weather and activity tags, not recommending already-owned categories, and avoiding duplicate category suggestions. They do **not** evaluate actual customer satisfaction or safety.

The seven retrieval examples use an explicitly defined source ID expected within top three results, or require no result for an unrelated query. This is a tiny synthetic acceptance suite, **not a statistically representative RAG benchmark**. The retriever is TF-IDF lexical cosine, not trained neural embeddings.

Local v1.0 package verification: 120 passed, 1 skipped PostgreSQL-only test; recommendation cases 6/6; retrieval cases 7/7. Verify GitHub Actions and any hosted demonstration independently after deployment.
