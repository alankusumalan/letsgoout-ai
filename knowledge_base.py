"""Grounded, deterministic TF-IDF retrieval over fictional product data.

This is lexical vector retrieval, NOT neural embeddings, and not a safety authority.
No network access, no user documents and no LLM calls occur in this module.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

from product_matcher import load_catalog

GUIDES_PATH = Path(__file__).parent / 'knowledge' / 'guides.json'
STOPWORDS = {'the','a','an','and','or','to','in','on','is','of','for','do','does','what','which','how','are','can','i','my','me','you','your','with','it','this','that','be','about','please','best','should','need','have'}


def tokens(text: str) -> list[str]:
    return [w for w in re.findall(r'[a-z0-9]+', str(text).lower()) if len(w) > 1 and w not in STOPWORDS]


def source_documents(products: list[dict] | None = None) -> list[dict]:
    """Each source ID is stable and traceable to the catalog or curated guide."""
    catalog = load_catalog() if products is None else products
    docs = []
    for product in catalog:
        description = (
            f"{product['name']} ({product['sku']}). Category: {product['category']}. "
            f"Activities: {', '.join(product['activities'])}. "
            f"Features: {', '.join(product['features'])}. "
            f"Product note: {product['note']}. "
            f"Demo price: IDR {product['price']:,}. "
            f"This is a fictional product; physical performance and stock are not verified."
        )
        docs.append({'source_id': f"product:{product['sku']}", 'title': product['name'], 'text': description})
    with open(GUIDES_PATH, encoding='utf-8') as handle:
        guide_rows = json.load(handle)
    for guide in guide_rows:
        docs.append({'source_id': f"guide:{guide['id']}", 'title': guide['title'], 'text': guide['content']})
    return docs


def search_knowledge(query: str, products: list[dict] | None = None, limit: int = 3) -> list[dict]:
    """Cosine-scored term-frequency / inverse-document-frequency lexical search.

    Results are strictly derived from the trusted fictional catalog and guides.
    """
    if not (1 <= limit <= 8):
        raise ValueError('Limit must be between 1 and 8.')
    if not isinstance(query, str) or not query.strip() or len(query) > 500:
        return []
    q = Counter(tokens(query))
    if not q:
        return []
    docs = source_documents(products)
    counts = [Counter(tokens(row['title'] + ' ' + row['text'])) for row in docs]
    n = len(counts)
    df = Counter()
    for words in counts:
        for word in words:
            df[word] += 1
    def weight(term: str) -> float:
        return 1.0 + math.log((1.0 + n) / (1.0 + df[term]))
    q_norm = math.sqrt(sum((freq * weight(term)) ** 2 for term, freq in q.items()))
    scores = []
    for row, words in zip(docs, counts):
        dot = sum(q[term] * words[term] * (weight(term) ** 2) for term in q if term in words)
        d_norm = math.sqrt(sum((freq * weight(term)) ** 2 for term, freq in words.items()))
        score = dot / (q_norm * d_norm) if d_norm and q_norm else 0.0
        if score >= 0.06:
            scores.append({**row, 'score': round(score, 4)})
    scores.sort(key=lambda row: (-row['score'], row['source_id']))
    return scores[:limit]


def grounded_answer(query: str, products: list[dict] | None = None) -> dict:
    matches = search_knowledge(query, products=products, limit=3)
    if not matches:
        return {'answer': 'No relevant verified information is available in the demo knowledge base. Please check the product details or ask a human specialist.', 'citations': [], 'retrieval': 'tfidf_lexical', 'grounded': False}
    lines = ['Relevant information found in the fictional catalog and guides:']
    for match in matches:
        lines.append(f"[{match['source_id']}] {match['text']}")
    lines.append('All product information is fictional. Check real product specifications and trip conditions before purchase or travel.')
    return {'answer': '\n\n'.join(lines), 'citations': [m['source_id'] for m in matches], 'retrieval': 'tfidf_lexical', 'grounded': True}
