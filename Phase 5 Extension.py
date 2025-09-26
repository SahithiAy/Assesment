import pandas as pd
import json
import google.generativeai as genai
import os
from dotenv import load_dotenv
import re
from jinja2 import Template


load_dotenv()
GENAI_API_KEY = os.getenv("GOOGLE_API_KEY")
genai.configure(api_key=GENAI_API_KEY)

d2c_df = pd.read_csv("Kasparro_Phase5_D2C_Synthetic_Dataset.xlsx - Sheet1.csv")  # replace with your CSV path


d2c_df['CAC'] = d2c_df['spend_usd'] / d2c_df['first_purchase'].replace(0, 1)
d2c_df['ROAS'] = d2c_df['revenue_usd'] / d2c_df['spend_usd'].replace(0, 1)
d2c_df['Retention'] = d2c_df['repeat_purchase'] / d2c_df['first_purchase'].replace(0, 1)

funnel_metrics = d2c_df.groupby('campaign_id').agg({
    'CAC': 'mean',
    'ROAS': 'mean',
    'Retention': 'mean',
    'revenue_usd': 'sum'
}).reset_index()

seo_df = d2c_df.groupby('seo_category').agg({
    'monthly_search_volume': 'mean',
    'conversion_rate': 'mean'
}).reset_index()

# High potential: high search volume & low conversion
seo_opportunities = seo_df[
    seo_df['monthly_search_volume'] > seo_df['monthly_search_volume'].mean()
].sort_values(by='conversion_rate', ascending=True)
top_seo_categories = seo_opportunities['seo_category'].head(3).tolist()


def clean_json_string(text):
    text = re.sub(r"```json|```", "", text, flags=re.IGNORECASE).strip()
    return text

def generate_creatives(category, insights_summary):
    prompt = f"""
Category: {category}
Insights: {insights_summary}

Task:
1. Create one ad headline (catchy, short, engaging)
2. Create one SEO meta description (max 160 chars)
3. Create one PDP product description

Return as JSON:
{{
    "ad_headline": "...",
    "seo_meta_description": "...",
    "pdp_text": "..."
}}
"""
    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        chat_session = model.start_chat(history=[])
        response = chat_session.send_message(prompt)
        content = clean_json_string(response.text)
        return json.loads(content)
    except Exception as e:
        print(f"Error generating creative for {category}: {e}")
        return {"ad_headline": None, "seo_meta_description": None, "pdp_text": None}

creative_outputs = []
for cat in top_seo_categories:
    insights_summary = d2c_df[d2c_df['seo_category']==cat][[
        'spend_usd','installs','signups','first_purchase','repeat_purchase','revenue_usd'
    ]].describe().to_dict()
    output = generate_creatives(cat, insights_summary)
    output['Category'] = cat
    creative_outputs.append(output)
    
    
output_json = {
    "funnel_metrics": funnel_metrics.to_dict(orient='records'),
    "seo_opportunities": seo_opportunities.to_dict(orient='records'),
    "creative_outputs": creative_outputs
}

with open("phase5_funnel_seo_insights.json", "w", encoding="utf-8") as f:
    json.dump(output_json, f, indent=4)

print("✅ Phase 5 insights saved as 'phase5_funnel_seo_insights.json'")