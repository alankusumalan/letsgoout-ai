"""Offline source-retrieval benchmark; no Groq credentials required.

Run: python -m scripts.evaluate_knowledge --output artifacts/knowledge_evaluation.json
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from knowledge_base import search_knowledge, grounded_answer

CASES = [
    ('windbreaker rain jacket', 'product:LGO-004'),
    ('hiking footwear fit', 'guide:fit'),
    ('cold weather layering', 'guide:cold'),
    ('How can I plan my budget for a hike', 'guide:budget'),
    ('what to bring camping', 'guide:camping'),
    ('zxqv meaningless turtle', None),
    ('scrum sprint velocity estimation', None),
]


def evaluate() -> dict:
    rows = []
    hits = 0
    for query, expected in CASES:
        actual = [doc['source_id'] for doc in search_knowledge(query, limit=3)]
        match = expected in actual if expected is not None else not actual
        hits += bool(match)
        rows.append({'question': query, 'expected_source': expected,
                     'retrieved_sources': actual, 'passed': match})
    return {'dataset': 'seven hand-written fictional evaluation queries',
            'retriever': 'TF-IDF lexical cosine',
            'passed': hits, 'total': len(rows),
            'top3_or_abstention_accuracy': round(hits / len(rows), 3),
            'timestamp_utc': datetime.now(timezone.utc).isoformat(),
            'results': rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='artifacts/knowledge_evaluation.json')
    args = parser.parse_args()
    result = evaluate()
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f"Knowledge retrieval evaluation: {result['passed']}/{result['total']} passed; report: {destination}")
    if result['passed'] != result['total']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
