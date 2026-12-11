import time
import streamlit as st
from openai import OpenAI
from ddgs import DDGS

# 1. Connect to Google Gemini (Free Tier via OpenAI-Compatible Endpoint)
client = OpenAI(
    api_key=st.secrets["GEMINI_API_KEY"],
    base_url="https://googleapis.com"
)

# 2. Page Setup
st.set_page_config(page_title="My Daily PESTLE Radar", layout="wide")
st.title("🌍 Daily PESTLE Intelligence Radar")
st.caption("Curated Sri Lankan & Global Updates • Nightly 30-Minute Briefing")

# 3. Curated Domains Grouped by PESTLE Relevance
SL_GOV = ["dgi.gov.lk", "documents.gov.lk", "parliament.lk", "pmd.gov.lk", "treasury.gov.lk", "cbsl.gov.lk"]
SL_NEWS = ["economynext.com", "ft.lk", "lankabusinessonline.com", "newswire.lk", "dailymirror.lk", "newsfirst.lk", "adaderana.lk"]
SL_TECH = ["readme.lk", "lankabusinessnews.com"]
SL_POLICY = ["publicfinance.lk", "veriteresearch.org", "ips.lk", "arutharesearch.org"]
INTL_FIN = ["reuters.com", "nikkei.com", "bloomberg.com", "ft.com", "wsj.com", "economist.com", "https://yahoo.com", "cnbc.com", "bbc.com"]
INTL_TECH = ["techcrunch.com", "theverge.com", "thedailyupside.com", "morningbrew.com", "cbinsights.com", "thediff.co"]

PESTLE_CONFIG = {
    "Political": {
        "icon": "🏛️",
        "sl_query": "Sri Lanka cabinet OR government OR parliament OR policy",
        "global_query": "global politics OR diplomatic OR government policy news",
        "domains": SL_GOV + SL_NEWS[:4] + ["reuters.com", "nikkei.com", "bbc.com"]
    },
    "Economic": {
        "icon": "📈",
        "sl_query": "Sri Lanka economy OR inflation OR IMF OR central bank OR trade",
        "global_query": "global economy OR markets OR interest rates OR trade news",
        "domains": ["treasury.gov.lk", "cbsl.gov.lk"] + SL_NEWS[:4] + SL_POLICY + INTL_FIN[:6]
    },
    "Social": {
        "icon": "👥",
        "sl_query": "Sri Lanka education OR health OR cost of living OR employment",
        "global_query": "global society OR public health OR workforce trends news",
        "domains": ["dgi.gov.lk"] + SL_NEWS + SL_POLICY + ["bbc.com"]
    },
    "Technological": {
        "icon": "💻",
        "sl_query": "Sri Lanka technology OR digital OR telecom OR AI",
        "global_query": "artificial intelligence OR cybersecurity OR tech innovation news",
        "domains": SL_TECH + ["economynext.com", "ft.lk"] + INTL_TECH + ["bbc.com"]
    },
    "Legal": {
        "icon": "⚖️",
        "sl_query": "Sri Lanka act OR bill OR gazette OR tax OR supreme court",
        "global_query": "new regulation OR compliance OR court ruling OR tax law news",
        "domains": ["documents.gov.lk", "parliament.lk", "cbsl.gov.lk"] + SL_NEWS[:5] + SL_POLICY
    },
    "Environmental": {
        "icon": "🌱",
        "sl_query": "Sri Lanka weather OR renewable energy OR agriculture OR climate",
        "global_query": "climate change OR renewable energy OR sustainability news",
        "domains": ["dgi.gov.lk"] + SL_NEWS + SL_POLICY + ["reuters.com", "bbc.com"]
    }
}

# 4. Search & Filter Functions
def scan_pestle_category(category_name, time_filter="d"):
    config = PESTLE_CONFIG[category_name]
    raw_results = ""
    errors = []
    count = 1

    # Run targeted Sri Lankan and Global searches across top curated domains
    sl_sites = " OR ".join([f"site:{d}" for d in config["domains"][:5]])
    global_sites = " OR ".join([f"site:{d}" for d in config["domains"][-4:]])

    queries = [
        f"({config['sl_query']}) ({sl_sites})",
        f"({config['global_query']}) ({global_sites})",
        config["sl_query"]  # Fallback broader search if strict site filters return nothing
    ]

    with DDGS() as ddgs:
        for q in queries:
            try:
                results = list(ddgs.text(q, timelimit=time_filter, max_results=5, backend="auto"))
                for item in results:
                    raw_results += f"[{count}] Title: {item.get('title')}\n"
                    raw_results += f"Snippet: {item.get('body')}\n"
                    raw_results += f"Link: {item.get('href')}\n\n"
                    count += 1
                time.sleep(1.2)  # Brief pause to prevent search rate limits
            except Exception as e:
                errors.append(str(e))

    return (raw_results if count > 1 else None), errors

def summarize_links(category_name, raw_results):
    prompt = f"""
    You are a fast news radar for the '{category_name}' category of a PESTLE analysis.
    Review the search results below and select the 6 to 8 most important, distinct updates (mix of Sri Lankan and Global if available).

    Strict Rules:
    - Remove duplicate stories covering the exact same event.
    - Keep each item brief so the user can scan everything in minutes and click links they want to read.
    - Format EVERY item strictly like this:

    ### [Clear Headline]
    [1 to 2 short sentences explaining what happened and why it matters.]  
    🔗 **Source:** [Publication Name] — [Click to Read](URL)

    Search Results:
    {raw_results}
    """

    response = client.chat.completions.create(
        model="gemini-2.5-flash",
        messages=[
            {"role": "system", "content": "You output clean markdown news alerts with clickable links and 1-2 sentence briefs."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.1
    )
    return response.choices[0].message.content

# 5. Sidebar Controls
with st.sidebar:
    st.header("⚙️ Radar Settings")
    timeframe = st.radio(
        "News Timeframe:",
        options=[("Last 24 Hours (Nightly Check)", "d"), ("Past Week", "w")],
        format_func=lambda x: x[0]
    )
    time_code = timeframe[1]

    st.markdown("---")
    if st.button("🔄 Refresh All 6 Tabs", use_container_width=True):
        st.session_state.clear()
        st.rerun()
    st.caption("Tip: Click a tab and press its Scan button to load news on demand.")

# 6. Create the 6 PESTLE Tabs
tab_names = [f"{PESTLE_CONFIG[k]['icon']} {k}" for k in PESTLE_CONFIG.keys()]
tabs = st.tabs(tab_names)

for tab, category in zip(tabs, PESTLE_CONFIG.keys()):
    with tab:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.subheader(f"{PESTLE_CONFIG[category]['icon']} {category} Updates")
        with col2:
            load_btn = st.button(f"Scan {category} News", key=f"btn_{category}", use_container_width=True)

        cache_key = f"data_{category}_{time_code}"

        if load_btn or cache_key in st.session_state:
            if cache_key not in st.session_state:
                with st.spinner(f"Scanning trusted sources for {category} news..."):
                    raw, errors = scan_pestle_category(category, time_code)
                    if raw:
                        st.session_state[cache_key] = summarize_links(category, raw)
                    else:
                        err_msg = f"\n\n**Debug Info:** `{errors[0]}`" if errors else ""
                        st.session_state[cache_key] = f"No updates returned. Try switching to **Past Week** in the left sidebar.{err_msg}"

            st.markdown(st.session_state[cache_key])
        else:
            st.info(f"Click **Scan {category} News** above to fetch today's headlines and links.")
