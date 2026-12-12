
import streamlit as st
import requests
import os
import re
from dotenv import load_dotenv

# Load API keys
load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Page settings
st.set_page_config(
    page_title="AI Business Research Agent",
    page_icon="🔎",
    layout="wide"
)

# Main heading
st.title("🔎 AI Business Research Agent")
st.write(
    "Enter any business name to research its products, "
    "customers, online presence and growth opportunities."
)

st.divider()


# FUNCTION 1: Search business information
def search_business(business_name):

    url = "https://api.tavily.com/search"

    queries = [
        f"{business_name} official website products services company",
        f"{business_name} target customers business model customers",
        f"{business_name} official website LinkedIn Instagram Facebook"
    ]

    all_results = []
    seen_urls = set()

    for query in queries:

        payload = {
            "api_key": TAVILY_API_KEY,
            "query": query,
            "search_depth": "basic",
            "max_results": 5,
            "include_answer": False
        }

        response = requests.post(
            url,
            json=payload,
            timeout=45
        )

        response.raise_for_status()

        data = response.json()

        for result in data.get("results", []):

            source_url = result.get("url", "")

            if source_url and source_url not in seen_urls:

                seen_urls.add(source_url)

                all_results.append({
                    "title": result.get("title", "Untitled"),
                    "url": source_url,
                    "content": result.get("content", "")
                })

    return all_results


# FUNCTION 2: Generate business report using Gemini
def generate_report(business_name, sources):

    source_text = ""

    for i, source in enumerate(sources, start=1):

        source_text += f"""
SOURCE [{i}]
Title: {source['title']}
URL: {source['url']}
Information: {source['content']}

"""

    prompt = f"""
You are a professional business research analyst.

Research the following business:

BUSINESS NAME: {business_name}

Use only the supplied source information for factual claims.

IMPORTANT RULES:

1. Never invent company information.
2. Never guess the target customers.
3. Do not invent websites or social media accounts.
4. If evidence is missing, write:
   NOT VERIFIED FROM SOURCES REVIEWED.
5. Cite factual statements using source numbers such as [1], [2].
6. Only use source numbers that exist in the supplied sources.
7. Clearly separate facts from recommendations.
8. Growth ideas are your recommendations, not confirmed company plans.
9. Keep the report concise, approximately one page.

GENERATE THESE SECTIONS:

### 1. What They Sell
Explain the company's products and services.

### 2. Target Customers
Explain who buys or uses their products and services.

### 3. Online Presence
Mention verified website and social media platforms.
Include source citations.

### 4. Three Growth Ideas
Give exactly three practical growth recommendations.
Explain why each could help.

### 5. Verification Status
List information that could not be verified.
Do not hide missing evidence.

### 6. Sources and Citations
Use the source numbers provided.
Do not invent citations or URLs.

PUBLIC RESEARCH SOURCES:

{source_text}
"""

    # Gemini API URL
    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/models/gemini-3.5-flash-lite:generateContent"
    )

    # Send API key securely in the request header
    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "maxOutputTokens": 2500
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=90
    )

    response.raise_for_status()

    data = response.json()

    return data["candidates"][0]["content"]["parts"][0]["text"]


# FUNCTION 3: Check citation references
def check_citations(report, sources):

    used_numbers = re.findall(
        r"\[(\d+)\]",
        report
    )

    valid_numbers = set(
        str(i) for i in range(1, len(sources) + 1)
    )

    invalid_numbers = [
        number for number in used_numbers
        if number not in valid_numbers
    ]

    return invalid_numbers


# USER INPUT
st.subheader("Business Information")

business_name = st.text_input(
    "Enter Business Name",
    placeholder="Example: Zomato, Nykaa, Tata Motors"
)


# RESEARCH BUTTON
if st.button("🔍 Research Business", use_container_width=True):

    if not business_name.strip():

        st.warning("Please enter a business name.")

    elif not TAVILY_API_KEY or not GEMINI_API_KEY:

        st.error(
            "API keys are missing. Please check your .env file."
        )

    else:

        try:

            # STEP 1: Search the web
            with st.spinner("Searching public business information..."):

                sources = search_business(
                    business_name.strip()
                )

            if not sources:

                st.warning(
                    "No useful information found. "
                    "Try another business name."
                )

            else:

                st.success(
                    f"Found {len(sources)} public sources."
                )

                # STEP 2: Generate report
                with st.spinner(
                    "AI is analysing information and preparing your report..."
                ):

                    report = generate_report(
                        business_name.strip(),
                        sources
                    )

                # STEP 3: Display report
                st.divider()

                st.title("📊 Business Research Report")

                st.caption(
                    f"Business: {business_name.strip()}"
                )

                st.markdown(report)

                # STEP 4: Citation validation
                invalid = check_citations(
                    report,
                    sources
                )

                st.divider()

                st.subheader("🔗 Public Research Sources")

                for i, source in enumerate(sources, start=1):

                    st.markdown(
                        f"**[{i}] [{source['title']}]"
                        f"({source['url']})**"
                    )

                    st.caption(
                        source["content"][:350]
                    )

                if invalid:

                    st.error(
                        "Some citation numbers do not match "
                        "the retrieved sources: "
                        + ", ".join(invalid)
                    )

                else:

                    st.success(
                        "All citation numbers refer to "
                        "retrieved sources. Please review "
                        "the source links to confirm each claim."
                    )

                # STEP 5: Download report
                report_file = report + "\n\n## Retrieved Sources\n"

                for i, source in enumerate(sources, start=1):

                    report_file += (
                        f"\n[{i}] {source['title']}: "
                        f"{source['url']}\n"
                    )

                st.download_button(
                    label="📥 Download Business Report",
                    data=report_file,
                    file_name="business_research_report.md",
                    mime="text/markdown",
                    use_container_width=True
                )

        except requests.HTTPError:

            st.error(
                "An API error occurred. Please check your API "
                "keys, account limits and API access."
            )

        except requests.RequestException:

            st.error(
                "Internet connection or API request error. "
                "Please check your connection and try again."
            )

        except (KeyError, IndexError, TypeError):

            st.error(
                "Could not read the AI response. "
                "Please try again or check the Gemini API response."
            )

        except Exception as error:

            st.error(
                f"Unexpected error: {error}"
            )


st.divider()

st.caption(
    "AI Business Research Agent | Python | Streamlit | "
    "Tavily | Google Gemini"
)
