# UFMS Performance Management System
Run locally:
```bash
pip install -r requirements.txt
streamlit run app.py
```
Optional Gemini integration: add `GEMINI_API_KEY = "your-key"` and optionally `GEMINI_MODEL = "gemini-flash-latest"` to Streamlit secrets. Never commit API keys.

The prototype uses synthetic employee records. Data is held in Streamlit session state and resets when the session ends. Use authentication, role-based permissions, a persistent database, audit controls and company-approved KPI/pay policies before live deployment. AI output is advisory; managers and HR retain all decisions.
