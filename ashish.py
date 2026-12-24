

import streamlit as st
import google.generativeai as genai
import pandas as pd
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from io import BytesIO
import re
from google.cloud import bigquery
from datetime import datetime
import json  # Import json module

st.set_page_config(layout="wide")
# Set the environment variable for Google Cloud authentication
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "test.json"
# Function to insert data into BigQuery
def save_to_bigquery(user_info, total_score, maturity_level, recommendations,assessment_json):
    # Define your BigQuery dataset and table
    dataset_id = "audit"  # Replace with your BigQuery dataset ID
    table_id = "auditplus"  # Replace with your BigQuery table name

    # Initialize BigQuery client
    client = bigquery.Client()

    # Prepare the data to be inserted
    rows_to_insert = [{
        "timestamp": datetime.now().isoformat(),
        "name": user_info["Name"],
        "company_name": user_info["Company Name"],
        "about_company": user_info["About"],
        "email": user_info["Email"],
        "domain": user_info["Domain"],
        "data_team_size": user_info["Data Team Size"],
        "ai_team_size": user_info["AI Team Size"],
        "total_score": total_score,
        "maturity_level": maturity_level,
        "reponse":assessment_json,
        "recommendations": recommendations
    }]

    # Insert data into BigQuery
    table_ref = f"{client.project}.{dataset_id}.{table_id}"
    errors = client.insert_rows_json(table_ref, rows_to_insert)

    if errors == []:
        print("Data has been inserted successfully.")
    else:
        print(f"Encountered errors while inserting rows: {errors}")

# Set your Google Gemini API key here
genai.configure(api_key="REDACTED")

# Define the questions and other data structures as in the original code
questions = {
    "A. Data Infrastructure & Accessibility": [
        "1. Is your organization’s data easily accessible for analysis across departments? (eg: Sales can access data from Marketing as needed)",
        "2. Do you integrate data from multiple sources (internal and external) to create a single source of truth? (eg: ERP systems and third-party data are combined for unified insights)",
        "3. Do you have the capability to capture and use real-time data for decision-making? (eg: inventory data updating in real-time for supply chain decisions)",
        "4. Is your data reliable, accurate, and regularly updated? (eg: there are minimal discrepancies in financial or customer data)"
    ],
    "B. Data Management & Governance": [
        "5. Is there a formal structure for data governance with clear roles, policies, and guidelines? (eg: designated data stewards and documented policies on data handling)",
        "6. Does your organization comply with relevant data protection regulations to manage privacy risks? (eg: GDPR, HIPAA compliance for sensitive data)",
        "7. Do you actively monitor and manage data privacy, encryption, and access controls? (eg: encryption standards are in place and regularly audited)",
        "8. Do you have data stewards assigned to maintain data quality, availability, and consistency across systems? (eg: a data manager reviews and validates data entries)"
    ],
    "C. Data-Driven Culture & Skill Development": [
        "9. Does leadership actively promote data-driven decision-making across the organization? (eg: executives encourage team decisions based on data, not intuition)",
        "10. Is there regular training provided to enhance data literacy and skills for all employees? (eg: workshops on data visualization or analytics tools)",
        "11. Are business and technical teams aligned on AI and analytics goals? (eg: data scientists and business analysts collaborate to ensure model relevance)",
        "12. Does your team use AI tools like ChatGPT or other chatbots to boost productivity? (eg: using chatbots for answering common queries or drafting reports)",
        "13. Are teams encouraged to leverage data insights to guide both daily and strategic decisions? (eg: managers routinely refer to analytics in team meetings)"
    ],
    "D. Data Engineering": [
        "14. Are there automated data pipelines in place for efficient ETL processes? (eg: data is automatically extracted from databases, cleaned, and stored for analysis)",
        "15. Is your data architecture designed to scale with increasing data volume and analytics needs? (eg: scalable cloud storage solutions are implemented)",
        "16. Do you use optimized storage solutions that balance cost and performance? (eg: frequently accessed data on faster storage, archival data on slower, cheaper storage)",
        "17. Is your data cleaned, transformed, and enriched to maximize its value for analytics? (eg: missing values are handled, and data is transformed to be analytics-ready)"
    ],
    "E. Data Analytics Capabilities & Usage": [
        "18. Does your organization have a well-defined North Star Metric that aligns with long-term goals? (e.g, A SaaS company might use customer retention as their North Star Metric, representing ongoing value.)",
        "19. Are key performance indicators (KPIs) consistently tracked and reviewed across departments to assess progress toward strategic goals? (eg., Marketing tracks customer acquisition cost (CAC), while Product tracks monthly active users (MAU).)",
        "20. Does your team effectively use descriptive and diagnostic analytics for routine insights? (eg: regularly reviewing performance dashboards to understand past trends)",
        "21. Does your analytics go beyond historical data to predict future outcomes? (eg: using predictive models to forecast sales or customer churn)",
        "22. Do non-technical teams have access to tools and training for self-service analytics? (eg: marketing can generate reports without needing a data analyst)",
        "23. Are analytics insights presented clearly and accessible to all relevant stakeholders? (eg: dashboards or reports are shared with department heads monthly)",
        "24. Does your organization use BI tools like Power-BI, Tableau, or Looker for data visualization and reporting?"
    ],
    "F. AI Implementation & Integration": [
        "25. Is there a dedicated data science team responsible for developing and testing advanced models? (eg: a team focused on machine learning for predictive analytics)",
        "26. Does your organization follow a structured process for model development, testing, and deployment? (eg: models are first validated in a test environment before production)",
        "27. Is Generative AI used within your organization to develop unique solutions, such as creating synthetic data, automating design processes, or generating insights from unstructured data (eg: text, images)?",
        "28. Are regular experiments (eg: A/B tests) conducted to validate hypotheses and optimize business outcomes? (eg: testing different marketing messages to see which drives more engagement)",
        "29. Have you explored or deployed AI use cases for generative applications like content creation or customer support? (eg: using AI to automate text responses or generate marketing copy)",
        "30. Is there a regular process to train AI models on updated data for improved performance? (eg: retraining recommendation models as customer preferences change)"
    ]
}

maturity_levels = [
    (120, 150, "Pioneer - At the Cutting Edge"),
    (90, 119, "Strategist - Ahead of the Curve"),
    (60, 89, "Practitioner - Functionally Mature"),
    (31, 59, "Explorer - Developing Capabilities"),
    (1, 30, "Beginner - Early Stages")
]

score_mapping = {
    "Not at all": 1,
    "Rarely": 2,
    "Sometimes": 3,
    "Often": 4,
    "Consistently/Always": 5
}

# CSS for larger font sizes and mobile view adjustments
st.markdown("""
    <style>
    .title { font-size: 28px !important; font-weight: bold; }
    .question { font-size: 18px !important; margin-top: 10px; }
    </style>
    """, unsafe_allow_html=True)

# Step 1: Initialize Session State Variables
if "page" not in st.session_state:
    st.session_state.page = 0
if "responses" not in st.session_state:
    st.session_state.responses = {}
if "total_score" not in st.session_state:
    st.session_state.total_score = 0
if "current_question_index" not in st.session_state:
    st.session_state.current_question_index = 0
if "user_info" not in st.session_state:
    st.session_state.user_info = {}

# Step 2: User Information Capture
if st.session_state.page == 0:
    st.image("Audit+.svg", width=200)
    st.title("AI Audit+ Maturity Assessment")

    st.header("User Information")
    name = st.text_input("Name")
    company_name = st.text_input("Organization Name")
    about_company = st.text_input("About Your Organization")
    email = st.text_input("Business Email ID")
    domain = st.selectbox("Domain", ["Finance", "Healthcare", "Retail", "Manufacturing", "Technology", "Pharma", "Other"])
    if domain == "Other":
        domain = st.text_input("Please specify your domain")
    data_team_size = st.selectbox("Size of Data Team (Analytics and Engineering)", ["None", "1-5", "6-10", "11-20", "21-50", "51+"])
    ai_team_size = st.selectbox("Size of AI Team", ["None", "1-5", "6-10", "11-20", "21-50", "51+"])

    if st.button("Start Assessment"):
        st.session_state.user_info = {
            "Name": name,
            "Company Name": company_name,
            "About": about_company,
            "Email": email,
            "Domain": domain,
            "Data Team Size": data_team_size,
            "AI Team Size": ai_team_size
        }
        st.session_state.page = 1

# Step 3: Display Questions One at a Time with Progress Bar
elif st.session_state.page == 1:
    category_names = list(questions.keys())
    total_questions = sum(len(qs) for qs in questions.values())

    # Display progress bar and percentage text
    progress = (st.session_state.current_question_index + 1) / total_questions
    st.progress(progress)
    st.write(f"Progress: {int(progress * 100)}%")

    if st.session_state.current_question_index < total_questions:
        category_index = 0
        questions_so_far = 0
        for idx, category in enumerate(category_names):
            category_length = len(questions[category])
            if questions_so_far + category_length > st.session_state.current_question_index:
                category_index = idx
                break
            questions_so_far += category_length

        category = category_names[category_index]
        question_index = st.session_state.current_question_index - questions_so_far
        question = questions[category][question_index]

        st.markdown(f"<div class='title'>{category}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='question'>{question}</div>", unsafe_allow_html=True)

        # Capture response via a vertical radio button
        response = st.radio(
            "Choose your response:",
            options=list(score_mapping.keys()),
            index=0,
            key=f"response_{st.session_state.current_question_index}"
        )

        # Process response and move to next question
        if st.button("Next"):
            score = score_mapping[response]
            st.session_state.responses[question] = score
            st.session_state.total_score += score
            st.session_state.current_question_index += 1

            if st.session_state.current_question_index >= total_questions:
                st.session_state.page = 2  # Move to recommendations after all questions
            else:
                st.rerun()

# Step 4: Show Recommendations and Generate PDF
elif st.session_state.page == 2:
    total_score = st.session_state.total_score
    user_info = st.session_state.user_info
    responses = st.session_state.responses  # Get the responses

    def get_maturity_level(score):
        for min_score, max_score, level in maturity_levels:
            if min_score <= score <= max_score:
                return level
        return "Undefined"

    maturity_level = get_maturity_level(total_score)

    # Create JSON data for questions and responses
    assessment_data = []
    for category, qs in questions.items():
        category_data = {"category": category, "questions": []}
        for q in qs:
            answer_score = responses.get(q, None)
            # Map score back to textual response
            answer_text = None
            for key, value in score_mapping.items():
                if value == answer_score:
                    answer_text = key
                    break
            category_data["questions"].append({
                "question": q,
                "answer": answer_text
            })
        assessment_data.append(category_data)

    # Convert assessment data to JSON string
    assessment_json = json.dumps(assessment_data, indent=2)

    # Generate recommendations
    def generate_recommendations(user_info, total_score, maturity_level, assessment_json):
        prompt = (
            f"The organization in the {user_info['Domain']} domain, {user_info['About']}, has a total maturity score of {total_score}, "
            f"classified as {maturity_level} with data team size of {user_info['Data Team Size']} and AI team size of {user_info['AI Team Size']}.\n"
            "Here are the AI & Analytics maturity assessment responses in JSON format:\n"
            f"{assessment_json}\n"
        )
        main_instruction = (
            "You are an AI & Analytics Consultant and Audit expert. Based on the provided responses, analyze and summarize the organization’s current state in AI, "
            "Analytics, and Generative AI without making assumptions or fabricating details. Provide targeted recommendations on key focus areas for improvement, "
            "with detailed actionable next steps for each. Additionally, provide industry insights on current trends and best practices "
            "in AI and Analytics. Suggest an AI audit for deeper strategic insights."
        )
        prompt += main_instruction

        model = genai.GenerativeModel('gemini-1.5-flash')
        messages = [{"role": "user", "parts": prompt}]
        response = model.generate_content(messages)
        return response.text

    recommendations = generate_recommendations(user_info, total_score, maturity_level, assessment_json)
    # Save data to BigQuery
    #save_to_bigquery(user_info, total_score, maturity_level, recommendations,assessment_json)

    # Format Markdown-like text in recommendations to HTML
    recommendations_html = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', recommendations)

    # Generate PDF with proper HTML-style formatting for recommendations
    def create_pdf(user_info, total_score, maturity_level, recommendations_html):
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = []

        # Title and Header
        title = Paragraph(f"<b>AI Audit+ Maturity Assessment Report</b>", styles["Title"])
        elements.append(title)
        elements.append(Spacer(1, 12))

        # User Information
        elements.append(Paragraph(f"<b>Organization:</b> {user_info['Company Name']}", styles["Normal"]))
        elements.append(Paragraph(f"<b>Domain:</b> {user_info['Domain']}", styles["Normal"]))
        elements.append(Paragraph(f"<b>Data Team Size:</b> {user_info['Data Team Size']}", styles["Normal"]))
        elements.append(Paragraph(f"<b>AI Team Size:</b> {user_info['AI Team Size']}", styles["Normal"]))
        elements.append(Paragraph(f"<b>Maturity Level:</b> {maturity_level}", styles["Normal"]))
        elements.append(Paragraph(f"<b>Total Score:</b> {total_score}", styles["Normal"]))
        elements.append(Spacer(1, 12))

        # Recommendations Section
        elements.append(Paragraph("<b>Recommendations:</b>", styles["Heading2"]))
        for line in recommendations_html.split('\n'):
            elements.append(Paragraph(line, styles["Normal"]))
            elements.append(Spacer(1, 12))
        elements.append(PageBreak())

        doc.build(elements)
        buffer.seek(0)
        return buffer

    # Generate and display PDF download button
    pdf_buffer = create_pdf(user_info, total_score, maturity_level, recommendations_html)
    st.download_button(
        label="Download PDF",
        data=pdf_buffer,
        file_name=f"{user_info['Company Name']}_AI_Audit_Report.pdf",
        mime="application/pdf"
    )

    # Display recommendations
    st.write("## Assessment Results")
    st.write(f"**Maturity Level:** {maturity_level}")
    st.write("## Recommendations Based on Your Assessment")
    st.write(recommendations)

    # Optionally, save assessment data including questions and answers
    # You can also save 'assessment_data' to a file or database as needed

