Set up environment
pip install -r requirements.txt


Add API keys to .env
GOOGLE_API_KEY=<your_gemini_key>
RAPID_API_KEY=<your_rapidapi_key>


Run scripts

Clean data: python Data_cleaning.py
Generate insights: python Insights.py
D2C funnel & creative outputs: python "Phase 5 Extension.py"

Launch Streamlit dashboards
streamlit run streamlit_insights.py
streamlit run streamlit_phase5.py