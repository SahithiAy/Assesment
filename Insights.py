import pandas as pd
import requests
import time
import json
import re
from jinja2 import Template
import google.generativeai as genai
import os
from dotenv import load_dotenv


load_dotenv()

GENAI_API_KEY = os.getenv("GOOGLE_API_KEY")  
RAPIDAPI_KEY = os.getenv("RAPID_API_KEY")

genai.configure(api_key=GENAI_API_KEY)

combined_df = pd.read_csv('googleplaystore_combined_cleaned.csv')


API_URL = "https://app-store-scraper-api.p.rapidapi.com/apps/search"
API_HEADERS = {
    "X-RapidAPI-Key": RAPIDAPI_KEY,
    "X-RapidAPI-Host": "app-store-scraper-api.p.rapidapi.com"
}

def get_appstore_data(app_name, retries=3, delay=2):
    """Fetch Apple App Store metadata via RapidAPI."""
    params = {"term": app_name, "country": "us", "limit": 1}
    for _ in range(retries):
        response = requests.get(API_URL, headers=API_HEADERS, params=params)
        if response.status_code == 200:
            data = response.json()
            if data.get("results"):
                return data["results"][0]
        time.sleep(delay)
    return None

unique_apps = combined_df['App'].dropna().unique()[:20]  # Only 20 apps
apple_data_list = []

for idx, app_name in enumerate(unique_apps):
    data = get_appstore_data(app_name)
    apple_data_list.append({
        "App": app_name,
        "Rating_Apple": data.get("averageUserRating") if data else None,
        "Reviews_Apple": data.get("userRatingCount") if data else None,
        "Price_Apple": data.get("price") if data else None,
        "Category_Apple": data.get("primaryGenreName") if data else None
    })
    print(f"Fetched Apple data for {idx+1}/{len(unique_apps)} apps")

apple_df = pd.DataFrame(apple_data_list)
combined_df = combined_df.merge(apple_df, on="App", how="left")


def clean_json_string(text):
    """Remove markdown backticks or extra whitespace."""
    text = re.sub(r"```json|```", "", text, flags=re.IGNORECASE).strip()
    return text

def generate_gemini_insight(app_name, reviews, metadata):
    prompt = f"""
App Name: {app_name}
Metadata: {metadata}
Reviews: {reviews[:1000]}  # limit to first 1000 chars

Task:
1. Summarize key insights about user sentiment, app strengths, weaknesses.
2. Provide actionable recommendations.
3. Provide a confidence score (0-1) based on data reliability.

Return as JSON:
{{
    "insight": "...",
    "recommendation": "...",
    "confidence": ...
}}
"""
    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        chat_session = model.start_chat(history=[])
        response = chat_session.send_message(prompt)
        content = clean_json_string(response.text)
        return json.loads(content)
    except Exception as e:
        print(f"Error parsing Gemini response for app {app_name}: {e}")
        return {"insight": None, "recommendation": None, "confidence": 0.0}


insights_list = []

for idx, app_name in enumerate(unique_apps):
    app_reviews = combined_df[combined_df['App']==app_name]['Translated_Review'].tolist()
    metadata = combined_df[combined_df['App']==app_name].iloc[0].to_dict()
    
    insight_result = generate_gemini_insight(app_name, app_reviews, metadata)
    insights_list.append({
        "App": app_name,
        "Insight": insight_result.get("insight"),
        "Recommendation": insight_result.get("recommendation"),
        "Confidence": insight_result.get("confidence")
    })
    
    print(f"Generated insights for {idx+1}/{len(unique_apps)} apps")


with open("app_insights.json", "w", encoding="utf-8") as f:
    json.dump(insights_list, f, indent=4)

print("✅ Insights JSON saved as app_insights.json")


#Report
template_html = """
<!DOCTYPE html>
<html>
<head><title>App Insights Report</title></head>
<body>
<h1>Executive Report: App Insights (20 Apps)</h1>
{% for row in insights %}
<h2>{{ row.App }}</h2>
<p><strong>Insight:</strong> {{ row.Insight }}</p>
<p><strong>Recommendation:</strong> {{ row.Recommendation }}</p>
<p><strong>Confidence Score:</strong> {{ row.Confidence }}</p>
<hr>
{% endfor %}
</body>
</html>
"""

template = Template(template_html)
report_html = template.render(insights=insights_list)

with open("executive_report.html", "w", encoding="utf-8") as f:
    f.write(report_html)

print("✅ Executive report saved as executive_report.html")
