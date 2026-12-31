# LetsGoOut AI 1.0 — REST API Reference

API docs: `http://127.0.0.1:8000/docs` when running locally. `X-API-Key` header is required for all paths except `/health`.

## Credentials and permissions

| Capability | Customer key | Operator key | Admin key |
|---|---:|---:|---:|
| Catalog and knowledge | ✓ | ✓ | ✓ |
| Recommendations and outfits | ✓ | ✓ | ✓ |
| Propose a stock change | ✕ | ✓ | ✕ |
| Approve / reject proposals | ✕ | ✕ | ✓ |
| Direct stock adjustment (legacy demo endpoint) | ✕ | ✕ | ✓ |
| Audit log / metrics | ✕ | ✕ | ✓ |

All three keys must differ. The credentials are role-specific static demo keys, **not real user identities**. Keep operator/admin keys out of Streamlit Secrets and public web clients.

## Endpoints

| Method | Route | Access | Purpose |
|---|---|---|---|
| GET | `/health` | public | Status and API version |
| GET | `/v1/products` | any valid role | Filter/paginate fictional catalog |
| GET | `/v1/products/{sku}` | any valid role | Product detail, demo stock, version |
| POST | `/v1/recommend` | any valid role | Budget-checked deterministic recommendation |
| POST | `/v1/outfit` | any valid role | Outfit recommendation |
| POST | `/v1/knowledge/search` | any valid role | Lexical TF-IDF top sources |
| POST | `/v1/knowledge/answer` | any valid role | Grounded answer with source IDs or abstention |
| POST | `/v1/operator/stock-requests?sku=LGO-001` | operator | Propose a change without applying it |
| GET | `/v1/admin/stock-requests` | admin | List approval requests |
| POST | `/v1/admin/stock-requests/{id}/approve` | admin | Apply approved change and record audit |
| POST | `/v1/admin/stock-requests/{id}/reject` | admin | Reject without stock mutation |
| PUT | `/v1/admin/products/{sku}/stock` | admin | Legacy direct demo adjustment |
| GET | `/v1/admin/audit` | admin | Stock change audit history |
| GET | `/v1/admin/metrics` | admin | Process-local request metrics |

## Request examples

### Recommendation

```json
{"activity":"hiking","weather":"rain","budget":1500000,"owned":["footwear"]}
```

### Knowledge answer

```json
{"query":"Is a windbreaker appropriate for rainy hiking?","limit":3}
```

Response contains `answer`, `citations` such as `product:LGO-004`, `grounded` and `retrieval=tfidf_lexical`. No supported source means the service abstains. Optional Groq summarization is a separate frontend step and is not required for this API endpoint.

### Operator stock request

`POST /v1/operator/stock-requests?sku=LGO-001`

```json
{"stock_quantity":5,"expected_version":1,"reason":"Recounted demo warehouse shelf"}
```

A successful submission returns `201` and `status=pending`. **No stock is changed.**

### Admin approval or rejection

`POST /v1/admin/stock-requests/1/approve`

```json
{"note":"Count confirmed by demo inventory reviewer"}
```

The admin should first review the proposed SKU, count, version and reason using `GET /v1/admin/stock-requests`. Successful approval writes a stock audit entry. Duplicate or stale approvals return `409`.

`POST /v1/admin/stock-requests/1/reject` uses the same `note` schema and does not change stock.

## Expected statuses

- `200`: successful read/update.
- `201`: accepted stock proposal.
- `401`: missing or invalid API key.
- `403`: role not permitted.
- `404`: missing SKU/request.
- `409`: stale inventory version or already reviewed.
- `422`: invalid request data.
- `503`: API credentials not configured or overlapping.

## Security and deployment note

No production user accounts, multi-tenant authorization, global rate limiting, payment actions or real inventory API. See [SECURITY.md](SECURITY.md). Do not expose `http://127.0.0.1:8000` as an internet backend URL; use HTTPS and suitable deployment security for any public API demo.
