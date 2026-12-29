[DEMO_SCRIPT_EN.md](https://github.com/user-attachments/files/36974814/DEMO_SCRIPT_EN.md)
# LetsGoOut AI v0.4 — 90-second English portfolio demo

**0–15 seconds — The problem**  
"Hi, I'm the developer of LetsGoOut AI. Outdoor shoppers often have trouble matching gear to trip conditions and budget. My goal was to build a testable assistant rather than a chatbot that invents product prices."

**15–35 seconds — Streamlit app**  
"Here's the English-first frontend. I'll ask for gear for a rainy day hike, set a budget, and tell it I already own boots. The application picks SKUs from a fictional catalog, calculates the total in Python and excludes footwear."

**35–55 seconds — FastAPI + database**  
"In version 0.4, I added a REST API with FastAPI and SQLAlchemy. It supports SQLite for local development and PostgreSQL. Here is Swagger UI. After authorizing with a demo API key, I can list products and request a recommendation."

**55–70 seconds — Stock-aware recommendations**  
"I'll set a fictional product's stock to zero through the demo admin endpoint. The next recommendation excludes it. The pricing and product selection rules remain deterministic."

**70–85 seconds — Test and reliability**  
"The repository contains automated Python tests, API contract tests, and a GitHub Actions workflow with a PostgreSQL test container. A separate evaluation checks recommendation constraints across six scenarios."

**85–90 seconds — Limitations**  
"This is a portfolio demo with fictional inventory. It does not process real orders, payments or customer data. The next step is production authentication and integrations."

**Recording tip:** Show the running application and actual green CI result. Do not claim deployment, a PostgreSQL integration test pass or any accuracy numbers that you have not verified in your environment.
