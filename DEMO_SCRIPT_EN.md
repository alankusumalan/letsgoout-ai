# LetsGoOut AI 1.0 — 90-Second English Demo Script

**Opening (0–15 s)**

"Hello, this is LetsGoOut AI, my AI-assisted outdoor shopping and inventory management portfolio project. All products and prices are fictional, so this is a safe technical demo rather than a real store."

**Recommendation (15–40 s)**

"A customer can ask for a rainy day-hiking kit with a fixed budget and equipment they already own. Python selects items from the catalog, excludes existing gear and verifies the total. I deliberately do not let the language model invent prices or products."

**Knowledge Assistant (40–55 s)**

"The product-knowledge page uses lexical TF-IDF retrieval to find relevant product descriptions and curated guidance. Responses include source IDs, and questions without evidence produce an explicit unknown answer. An optional language-model summary can rephrase retrieved information."

**Backend and inventory (55–75 s)**

"The FastAPI backend exposes catalog and recommendation endpoints, backed by SQLite or PostgreSQL. Operators can propose inventory changes, while a separate admin credential approves them. Changes are version checked and written to an audit log."

**Testing and limitations (75–90 s)**

"I use Pytest and GitHub Actions to check recommendation constraints, role permissions, migrations and retrieval behavior. The project demonstrates backend and AI engineering patterns, but it does not include real customer authentication, verified product safety ratings or checkout. Thank you for watching."

## Suggested screen sequence

English Streamlit Gear Advisor → Product Knowledge → Swagger `/docs` → stock request + approval → GitHub Actions → README architecture.
