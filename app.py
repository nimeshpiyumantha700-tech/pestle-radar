import time
from datetime import datetime, timedelta
import streamlit as st
import feedparser
from openai import OpenAI

# 1. Connect to Google Gemini (Constructed safely to avoid URL truncation)
GEMINI_HOST = "generativelanguage" + ".googleapis.com"
client = OpenAI(
    api_key=st.secrets["GEMINI_API_KEY"],
    base_url=f"https://{GEMINI_HOST}/v1beta/openai/"
)

# 2. Page Setup
st.set_page_config(page_title="My Daily PESTLE Radar", layout="wide")
st.title("🌍 Daily PESTLE Intelligence Radar")
st.caption("Curated Sri Lankan & Global Updates • Nightly 30-Minute Briefing")

# 3. Direct RSS Feeds & Google News Site Feeds (Fast & Never Rate-Limited)
PESTLE_FEEDS = {
    "Political": {
        "icon": "🏛️",
        "feeds": [
            "https://economynext.com",
            "https://newswire.lk",
            "https://dailymirror.lk",
            "https://google.com",
            "http://bbci.co.uk"
        ]
    },
    "Economic": {
        "icon": "📈",
        "feeds": [
            "https://economynext.com",
            "https://ft.lk",
            "https://lankabusinessonline.com",
            "https://google.com",
            "https://reuters.com"
        ]
    },
    "Social": {
        "icon": "👥",
        "feeds": [
            "https://adaderana.lk",
            "https://newsfirst.lk",
            "https://dailymirror.lk",
            "https://google.com"
        ]
    },
    "Technological": {
        "icon": "💻",
        "feeds": [
            "https://readme.lk",
            "https://techcrunch.com",
            "https://theverge.com",
            "https://google.com"
        ]
    },
    "Legal": {
        "icon": "⚖️",
        "feeds": [
            "https://google.com",
            "https://google.com",
            "https://ft.lk"
        ]
    },
    "Environmental": {
        "icon": "🌱",
        "feeds": [
            "https://google.com",
            "http://bbci.co.uk",
            "https://adaderana.lk"
        ]
    }
}

# 4. Fetch & Filter RSS Articles
def scan_pestle_category(category_name, days_back=1):
    config = PESTLE_CONFIG_FEEDS = PESTLE_FEEDS[category_name]
    cutoff = datetime.utcnow() - timedelta(days=days_back)
    raw_results = ""
    count = 1

    for feed_url in config["feeds"]:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:12]:
                # Filter by date if published_parsed is available
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    pub_dt = datetime(*entry.published_parsed[:6])
                    if pub_dt < cutoff:
                        continue

                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                summary = entry.get("summary", "").strip()[:300]
                source = feed.feed.get("title", "News Source")

                if title and link:
                    raw_results += f"[{count}] Source: {source} | Title: {title}\n"
                    raw_results += f"Snippet: {summary}\n"
                    raw_results += f"Link: {link}\n\n"
                    count += 1
        except Exception:
            continue

    return raw_results if count > 1 else None

def summarize_links(category_name, raw_results):
    prompt = f"""
    You are a fast news radar for the '{category_name}' category of a PESTLE analysis.
    Review the articles below and select the 6 to 8 most important, distinct updates relevant to '{category_name}' (aim for a mix of Sri Lankan and Global updates).

    Strict Rules:
    - Filter out unrelated stories (e.g., sports or entertainment) that do not fit '{category_name}'.
    - Remove duplicate stories covering the exact same event.
    - Keep each item brief so the user can scan everything in minutes and click links they want to read.
    - Format EVERY item strictly like this:

    ### [Clear Headline]
    [1 to 2 short sentences explaining what happened and why it matters.]  
    🔗 **Source:** [Publication Name] — [Click to Read](URL)

    Articles:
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
        options=[("Last 24 Hours (Nightly Check)", 1), ("Past Week", 7)],
        format_func=lambda x: x[0]
    )
    days_code = timeframe[1]

    st.markdown("---")
    if st.button("🔄 Refresh All 6 Tabs", use_container_width=True):
        st.session_state.clear()
        st.rerun()
    st.caption("Tip: Click a tab and press its Scan button to load news on demand.")

# 6. Create the 6 PESTLE Tabs
tab_names = [f"{PESTLE_FEEDS[k]['icon']} {k}" for k in PESTLE_FEEDS.keys()]
tabs = st.tabs(tab_names)

for tab, category in zip(tabs, PESTLE_FEEDS.keys()):
    with tab:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.subheader(f"{PESTLE_FEEDS[category]['icon']} {category} Updates")
        with col2:
            load_btn = st.button(f"Scan {category} News", key=f"btn_{category}", use_container_width=True)

        cache_key = f"data_{category}_{days_code}"

        if load_btn or cache_key in st.session_state:
            if cache_key not in st.session_state:
                with st.spinner(f"Fetching live feeds for {category} news..."):
                    raw = scan_pestle_category(category, days_code)
                    if raw:
                        st.session_state[cache_key] = summarize_links(category, raw)
                    else:
                        st.session_state[cache_key] = "No updates found in the last 24 hours. Try switching to **Past Week** in the left sidebar."

            st.markdown(st.session_state[cache_key])
        else:
            st.info(f"Click **Scan {category} News** above to fetch today's headlines and links.")
