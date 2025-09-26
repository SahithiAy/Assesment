import streamlit as st
import pandas as pd
import google.generativeai as genai
import os
import re
from dotenv import load_dotenv
import json

load_dotenv()
GENAI_API_KEY = os.getenv("GOOGLE_API_KEY")
genai.configure(api_key=GENAI_API_KEY)


d2c_df = pd.read_csv("Kasparro_Phase5_D2C_Synthetic_Dataset.xlsx - Sheet1.csv")


def clean_json_string(text):
    return re.sub(r"```json|```", "", text, flags=re.IGNORECASE).strip()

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
        st.error(f"Error generating creative for {category}: {e}")
        return {"ad_headline": None, "seo_meta_description": None, "pdp_text": None}


st.title("Phase 5: AI-Powered Creative Generator")

st.markdown("""
Select an SEO category from your D2C dataset to generate AI-powered marketing creatives.
""")

# Unique categories for selection
categories = d2c_df['seo_category'].unique().tolist()
selected_category = st.selectbox("Select SEO Category", categories)

if selected_category:
    # Show funnel metrics for the category
    metrics = d2c_df[d2c_df['seo_category']==selected_category][[
        'spend_usd','installs','signups','first_purchase','repeat_purchase','revenue_usd'
    ]]
    metrics['CAC'] = metrics['spend_usd'] / metrics['first_purchase'].replace(0,1)
    metrics['ROAS'] = metrics['revenue_usd'] / metrics['spend_usd'].replace(0,1)
    metrics['Retention'] = metrics['repeat_purchase'] / metrics['first_purchase'].replace(0,1)
    st.subheader("Funnel Metrics")
    st.dataframe(metrics[['CAC','ROAS','Retention','revenue_usd']].describe().round(2))

    # Generate AI creatives
    if st.button("Generate AI Creatives"):
        insights_summary = metrics.describe().to_dict()
        creative_outputs = generate_creatives(selected_category, insights_summary)

        st.subheader("AI-Powered Creative Outputs")
        st.markdown(f"**Ad Headline:** {creative_outputs.get('ad_headline')}")
        st.markdown(f"**SEO Meta Description:** {creative_outputs.get('seo_meta_description')}")
        st.markdown(f"**PDP Text:** {creative_outputs.get('pdp_text')}")
