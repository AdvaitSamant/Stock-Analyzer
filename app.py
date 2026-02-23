import streamlit as st
import yfinance as yf
import pandas as pd 
from openai import OpenAI
import praw
from gnews import GNews

def calculate_technical_indicators(df):
    df = df.copy()  # Create a copy

    # Perform calculations on the copy
    df["SMA_20"] = df["Close"].rolling(window=20).mean()
    df["SMA_50"] = df["Close"].rolling(window=50).mean()

    delta = df["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df["RSI"] = 100 - (100 / (1 + rs))

    latest = df.iloc[-1]

    if latest['SMA_20'] > latest['SMA_50']:
        trend = "Uptrend(Bullish)"
    else:
        trend = "Downtrend(Bearish)"

    # Return BOTH the dataframe (for charting) and the metrics (for AI)
    metrics = {
        "current_price": latest["Close"],
        "SMA_20": latest["SMA_20"],
        "SMA_50": latest["SMA_50"],
        "RSI": latest["RSI"],
        "trend": trend
    }
    
    return df, metrics

def get_ai_analysis(ticker, tech_data, stock_info):
    """
    Sends data to Liquid LFM 2.5 Thinking model for deep reasoning.
    """
    
    # We ask the model to "Think step-by-step" to utilize its reasoning capabilities
    prompt = f"""
    You are a financial analyst using the Liquid LFM reasoning model.
    Analyze the Indian stock {ticker} based on the following verified technical data.
    
    TECHNICAL DATA (Locally Calculated):
    - Price: ₹{tech_data['current_price']:.2f}
    - RSI (14-day): {tech_data['RSI']:.2f}
    - Trend: {tech_data['trend']} (SMA20 vs SMA50)
    
    FUNDAMENTAL CONTEXT:
    - Sector: {stock_info.get('sector', 'Unknown')}
    - PE Ratio: {stock_info.get('trailingPE', 'N/A')}
    - Market Cap: ₹{stock_info.get('marketCap', 0) / 10**7:.2f} Crores
    
    YOUR TASK:
    Think through this step-by-step:
    1. Analyze the RSI: Is it giving a buy signal (<30) or sell signal (>70)?
    2. Analyze the Trend: Does the Moving Average alignment support a trade?
    3. Evaluate Valuation: Is the PE ratio high or low for this sector?
    4. Synthesis: Combine these factors into a single conclusion.
    
    OUTPUT:
    Provide a concise "Investment Memo" ending with a clear verdict: BUY, SELL, or WATCH.
    """
    
    try:
        completion = client.chat.completions.create(
            extra_headers={
                "HTTP-Referer": "https://localhost:8501", # Required by OpenRouter
                "X-Title": "Stock Analyzer App",
            },
            # 🔴 EXACT MODEL ID FOR LIQUID LFM 2.5 THINKING
            model="liquid/lfm-2.5-1.2b-thinking:free", 
            messages=[
                {"role": "system", "content": "You are a helpful financial assistant. Think logically."},
                {"role": "user", "content": prompt},
            ],
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"Error connecting to OpenRouter: {e}"

# --- 1. CONFIGURATION & SETUP ---
st.set_page_config(page_title="Indian Stock Analyst", layout="wide")

# Custom CSS for "Light Brown" Styling and Cards
st.markdown("""
    <style>
    /* Main Background adjustments (optional, keeps it clean) */
    .stApp {
        background-color: #FAFAFA;
    }
    
    /* Styled Containers for Metrics */
    .metric-card {
        background-color: #FAF3E0; /* Extremely light brown/beige */
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #E0D6C2;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.05);
        text-align: center;
    }
    
    /* Styling the AI Analysis Box */
    .ai-box {
        background-color: #FDFBF7;
        padding: 20px;
        border-left: 5px solid #C5B396; /* Darker brown accent */
        border-radius: 5px;
    }
    
    /* Remove default Streamlit top padding */
    .block-container {
        padding-top: 2rem;
    }
    </style>
""", unsafe_allow_html=True)

# --- SECRETS MANAGEMENT ---

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=st.secrets["OPENROUTER_API_KEY"],
)

# --- 2. DATA FUNCTIONS ---

@st.cache_data
def load_nifty500_symbols():
    url = "https://raw.githubusercontent.com/kprohith/nse-stock-analysis/master/ind_nifty500list.csv"
    try:
        df = pd.read_csv(url)
        df['Display_Label'] = df['Symbol'] + " - " + df['Company Name']
        return df['Display_Label'].tolist()
    except:
        return ["RELIANCE - Reliance Industries", "TCS - Tata Consultancy Services", "INFY - Infosys"]

def calculate_technical_indicators(df):
    df = df.copy()
    # SMA Calculation
    df["SMA_20"] = df["Close"].rolling(window=20).mean()
    df["SMA_50"] = df["Close"].rolling(window=50).mean()

    # RSI Calculation
    delta = df["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df["RSI"] = 100 - (100 / (1 + rs))

    latest = df.iloc[-1]
    
    # Trend Logic
    if latest['SMA_20'] > latest['SMA_50']:
        trend = "Bullish (Uptrend)"
    else:
        trend = "Bearish (Downtrend)"

    metrics = {
        "current_price": latest["Close"],
        "SMA_20": latest["SMA_20"],
        "SMA_50": latest["SMA_50"],
        "RSI": latest["RSI"],
        "trend": trend
    }
    return df, metrics

def get_ai_analysis(ticker, tech_data, stock_info):
    prompt = f"""
    You are a senior financial analyst. Provide a strictly professional investment memo for {ticker}.
    
    DATA SUMMARY:
    - Price: {tech_data['current_price']:.2f}
    - RSI: {tech_data['RSI']:.2f}
    - Trend: {tech_data['trend']}
    - PE Ratio: {stock_info.get('trailingPE', 'N/A')}
    - Sector: {stock_info.get('sector', 'Unknown')}
    
    OUTPUT FORMAT:
    1. Executive Summary
    2. Technical Analysis (RSI & Trend interpretation)
    3. Fundamental Check (Valuation context)
    4. Final Verdict (BUY / HOLD / SELL)
    """
    
    try:
        completion = client.chat.completions.create(
            model="liquid/lfm-2.5-1.2b-thinking:free", 
            messages=[{"role": "user", "content": prompt}],
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"Error: {e}"

# Reddit Scraper
def reddit_posts(ticker):
    stock = ticker.replace(".NS", "")
    reddit_read_only = praw.Reddit(
        client_id = st.secrets["REDDIT_CLIENT_ID"],
        client_secret = st.secrets["REDDIT_CLIENT_SECRET"],
        user_agent = "redscraper"
    )
    results = []
    limit = 30
    subreddit = reddit_read_only.subreddit("indianstockmarket")
    for post in subreddit.search(query = stock, sort = "new", limit = limit):
        results.append({"title": post.title,
                        "score": post.score,
                        "url": post.url,
                        "comments": post.num_comments,
                        "created": post.created_utc})
        
    return results

def get_reddit_ai_analysis(ticker, reddit_posts):
    if not reddit_posts:
        return "No significant Reddit discussion found for this stock."

    # Prepare a compact text summary for the AI
    reddit_text = ""
    for post in reddit_posts[:10]:  # limit to avoid token explosion
        reddit_text += f"- {post['title']} (Score: {post['score']}, Comments: {post['comments']})\n"

    prompt = f"""
    You are a professional financial sentiment analyst specializing in the Indian equity markets.

    Analyze public Reddit discussions related to the Indian stock {ticker}, sourced from the subreddit r/IndianStockMarket.
    Base your analysis strictly on the content provided below.

    REDDIT DISCUSSION DATA:
    {reddit_text}

    ANALYSIS REQUIREMENTS:

    1. Overall Sentiment Assessment  
    - Classify the prevailing sentiment as Bullish, Bearish, or Neutral.
    - Briefly justify the classification using observable discussion patterns.

    2. Key Positive Factors (Reasons to Consider Buying)  
    - Present concise, non-repetitive bullet points.
    - Include only factors supported by multiple Reddit discussions.
    - Avoid speculation or unverified claims.

    3. Key Risk Factors (Reasons for Caution or Avoidance)  
    - Present concise, non-repetitive bullet points.
    - Highlight concerns such as valuation, governance, earnings risk, macro exposure, or excessive retail hype.
    - Exclude duplicate or overlapping points.

    4. Behavioral Signals  
    - Identify signs of retail speculation, herd behavior, panic, or excessive optimism, if present.
    - Clearly state whether discussion appears fundamentally driven or sentiment-driven.

    5. Alignment With Technical Analysis  
    - State whether Reddit sentiment supports, contradicts, or is neutral relative to technical indicators (RSI, trend direction).
    - Provide a short, objective explanation.

    FORMATTING AND STYLE RULES:

    - Use clear section headings.
    - Use bullet points where appropriate.
    - Maintain a strictly professional, neutral, and analytical tone.
    - Avoid casual language, slang, or emotional expressions.
    - Ensure relevance to the Indian stock market context.
    - Do not repeat points across sections.

    OUTPUT FORMAT (STRICT):

    Reddit Sentiment Summary for {ticker}
    
    Overall Sentiment:
    - <Bullish / Bearish / Neutral>
    - <1–2 line justification>
    (Space here for clarity)
    Positive Factors:
    - Point 1
    - Point 2
    (Space here for clarity)
    Risk Factors:
    - Point 1
    - Point 2
    (Space here for clarity)
    Behavioral Observations:
    - <Concise observation>
    (Space here for clarity)
    Sentiment vs Technical Indicators:
    - <Support / Contradict / Neutral>
    - <Brief explanation>
    """ 

    try:
        completion = client.chat.completions.create(
            model="liquid/lfm-2.5-1.2b-thinking:free",
            messages=[{"role": "user", "content": prompt}],
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"Reddit AI Analysis Error: {e}"
    
def get_stock_news_urls(ticker, max_results=30):
    google_news = GNews(language='en', country='IN', max_results=max_results)
    stock = ticker.replace(".NS", "")
    news_items = google_news.get_news(stock)

    return news_items

def get_news_ai_analysis(ticker, news_articles_text):
    """
    Performs AI-driven news analysis for an Indian stock
    using extracted article content.
    """

    if not news_articles_text.strip():
        return "No relevant news articles available for analysis."

    prompt = f"""
    You are a professional equity research analyst specializing in the Indian stock market.

    Analyze the following verified news articles related to the Indian stock {ticker}.
    Base your analysis strictly on the information provided below.
    Do not introduce assumptions or external data.

    NEWS ARTICLES:
    {news_articles_text}

    ANALYSIS REQUIREMENTS:

    1. News Sentiment Overview
    - Classify the overall sentiment as Positive, Negative, or Neutral.
    - Justify briefly based on recurring themes in the news.

    2. Key Positive Developments (Reasons to Consider Buying)
    - Provide concise, non-repetitive bullet points.
    - Include only material developments such as earnings, expansion, regulatory relief, order wins, or strategic initiatives.

    3. Key Risks and Concerns (Reasons for Caution)
    - Provide concise, non-repetitive bullet points.
    - Highlight risks such as earnings pressure, regulatory issues, macroeconomic exposure, sectoral headwinds, or governance concerns.

    4. Market Impact Assessment
    - Indicate whether the news flow is likely to have a Short-Term Impact, Long-Term Impact, or Limited Impact on the stock.
    - Briefly explain why.

    5. Alignment With Technical Indicators
    - State whether the news sentiment supports, contradicts, or is neutral relative to prevailing technical trends.
    - Keep this assessment objective and concise.

    FORMAT AND STYLE RULES:
    - Use clear section headings.
    - Use bullet points where appropriate.
    - Maintain a strictly professional and analytical tone.
    - Avoid casual language, speculation, or hype.
    - Ensure relevance to the Indian equity market.
    - Do not repeat points across sections.

    OUTPUT FORMAT (STRICT):

    News Analysis Summary for {ticker}

    1. Overall News Sentiment:
    - <Positive / Negative / Neutral>
    - <1–2 line justification>

    2. Positive Factors:
    - Point 1
    - Point 2

    3. Risk Factors:
    - Point 1
    - Point 2

    4. Market Impact:
    - <Short-Term / Long-Term / Limited>
    - <Brief explanation>

    5. News vs Technical Indicators:
    - <Support / Contradict / Neutral>
    - <Brief explanation>
    """

    try:
        completion = client.chat.completions.create(
            model="liquid/lfm-2.5-1.2b-thinking:free",
            messages=[{"role": "user", "content": prompt}],
        )
        return completion.choices[0].message.content

    except Exception as e:
        return f"News AI Analysis Error: {e}"

def get_final_ai_summary(ticker, technical_memo, reddit_memo, news_memo):
    """
    Aggregates Technical, Reddit, and News AI analyses
    into a single final investment summary.
    """

    prompt = f"""
    You are a senior equity research strategist specializing in Indian stock markets.

    You are provided with three independent analyst reports for the Indian stock {ticker}:
    1. Technical & Fundamental Analysis
    2. Reddit Sentiment Analysis
    3. News-Based Analysis

    Your task is to synthesize these perspectives into a single, coherent investment summary.
    Do NOT introduce new data or assumptions.
    Base your conclusions strictly on the inputs provided.

    TECHNICAL & FUNDAMENTAL ANALYST MEMO:
    {technical_memo}

    REDDIT SENTIMENT ANALYST MEMO:
    {reddit_memo}

    NEWS ANALYST MEMO:
    {news_memo}

    ANALYSIS REQUIREMENTS:

    1. Signal Summary
    - Briefly summarize what each source indicates (technical, Reddit, news).
    - Identify areas of agreement or disagreement.

    2. Positive Considerations
    - List concise, non-repetitive reasons supporting a positive outlook.
    - Include only points corroborated by at least one analysis source.

    3. Risk Considerations
    - List concise, non-repetitive risks or concerns.
    - Highlight conflicts between sentiment, news, and technical indicators if any.

    4. Signal Alignment Assessment
    - State whether signals are Aligned, Partially Aligned, or Conflicting.
    - Briefly explain why.

    5. Final Investment View
    - Provide a single verdict: BUY, HOLD, or AVOID.
    - Assign a confidence level: High / Medium / Low.
    - Justify the verdict objectively.

    STYLE AND FORMAT RULES:
    - Maintain a strictly professional and neutral tone.
    - Use clear section headings.
    - Use bullet points where appropriate.
    - Avoid repetition across sections.
    - Ensure relevance to the Indian equity market.
    - Do not use casual language or speculation.

    OUTPUT FORMAT (STRICT):

    Final Investment Summary for {ticker}

    1. Signal Overview:
    - Technical Analysis: <Brief summary>
    - Reddit Sentiment: <Brief summary>
    - News Analysis: <Brief summary>

    2. Positive Factors:
    - Point 1
    - Point 2

    3. Risk Factors:
    - Point 1
    - Point 2

    4. Signal Alignment:
    - <Aligned / Partially Aligned / Conflicting>
    - <Brief explanation>

    5. Final Verdict:
    - Recommendation: <BUY / HOLD / AVOID>
    - Confidence Level: <High / Medium / Low>
    - Rationale: <2–3 concise lines>
    """

    try:
        completion = client.chat.completions.create(
            model="liquid/lfm-2.5-1.2b-thinking:free",
            messages=[{"role": "user", "content": prompt}],
        )
        return completion.choices[0].message.content

    except Exception as e:
        return f"Final AI Summary Error: {e}"



# --- 3. MAIN UI LAYOUT ---

st.header("Indian Stock Market Analysis")
st.markdown("Professional Technical & AI-Driven Insights")

# A. Input Section
with st.container():
    col1, col2 = st.columns([3, 1])
    with col1:
        stock_options = load_nifty500_symbols()
        selected_option = st.selectbox("Select Asset", options=stock_options, index=0)
    with col2:
        st.write("") # Spacer
        st.write("") # Spacer
        analyze_btn = st.button("Generate Report", type="primary", use_container_width=True)

ticker_symbol = selected_option.split(" - ")[0]

# B. Analysis Section
if analyze_btn:
    st.divider() # Separation Line
    
    symbol = ticker_symbol
    if not symbol.endswith(".NS"):
        symbol += ".NS"
    
    with st.spinner(f"Fetching data for {symbol}..."):
        try:
            stock = yf.Ticker(symbol)
            hist = stock.history(period="6mo")
            info = stock.info
            
            if len(hist) < 50:
                st.error("Insufficient historical data for analysis.")
            else:
                # Calculations
                tech_df, metrics = calculate_technical_indicators(hist)
                
                # --- SECTION 1: KEY METRICS (Custom Styled) ---
                st.subheader("Market Snapshot")
                
                # Using HTML columns to apply the 'light brown' card style
                m_col1, m_col2, m_col3, m_col4 = st.columns(4)
                
                with m_col1:
                    st.markdown(f"""
                        <div class="metric-card">
                            <small>Current Price</small><br>
                            <h3>₹{metrics['current_price']:.2f}</h3>
                        </div>
                    """, unsafe_allow_html=True)
                    
                with m_col2:
                    st.markdown(f"""
                        <div class="metric-card">
                            <small>RSI (14-Day)</small><br>
                            <h3>{metrics['RSI']:.1f}</h3>
                        </div>
                    """, unsafe_allow_html=True)
                    
                with m_col3:
                    st.markdown(f"""
                        <div class="metric-card">
                            <small>Market Trend</small><br>
                            <h3>{metrics['trend'].split()[0]}</h3>
                        </div>
                    """, unsafe_allow_html=True)

                with m_col4:
                    st.markdown(f"""
                        <div class="metric-card">
                            <small>PE Ratio</small><br>
                            <h3>{info.get('trailingPE', 'N/A')}</h3>
                        </div>
                    """, unsafe_allow_html=True)
                
                st.write("") # Margin
                st.divider() # Separation Line

                # --- SECTION 2: TECHNICAL CHART ---
                st.subheader("Price vs Moving Averages")
                st.caption("Comparison of 20-Day (Short Term) vs 50-Day (Medium Term) Moving Averages")
                
                # Plot
                st.line_chart(tech_df[['Close', 'SMA_20', 'SMA_50']].iloc[-120:], color=["#000000", "#FF4B4B", "#1E90FF"])
                
                st.divider() # Separation Line

                # --- SECTION 3: AI MEMO ---
                st.subheader("Stock Analyst Memo")
                
                with st.spinner("Compiling analysis..."):
                    ai_response = get_ai_analysis(symbol, metrics, info)
                    
                    # Wrap AI response in the styled box
                    st.markdown(f"""
                        <div class="ai-box">
                            {ai_response}
                        </div>
                    """, unsafe_allow_html=True)
               
                st.divider()

                st.subheader("Reddit Analyst Memo")
                
                with st.spinner("Compiling analysis..."):
                    reddit_data = reddit_posts(symbol)
                    ai_response = get_reddit_ai_analysis(symbol, reddit_data)
                    
                    # Wrap AI response in the styled box
                    st.markdown(f"""
                        <div class="ai-box">
                            {ai_response}
                        </div>
                    """, unsafe_allow_html=True)
                
                st.divider()
                st.subheader("News Analyst Memo")

                with st.spinner("Compiling analysis..."):
                    news_items = get_stock_news_urls(symbol, max_results=20)
                    news_text = ""
                    for item in news_items:
                        news_text += f"{item['title']}\n{item['description']}\n\n"
                    
                    ai_response = get_news_ai_analysis(symbol, news_text)
                    
                    # Wrap AI response in the styled box
                    st.markdown(f"""
                        <div class="ai-box">
                            {ai_response}
                        </div>
                    """, unsafe_allow_html=True)
                
                st.divider()
                st.subheader("Final Investment Summary")

                with st.spinner("Compiling final summary..."):
                    tech_memo = get_ai_analysis(symbol, metrics, info)
                    reddit_memo = get_reddit_ai_analysis(symbol, reddit_data)
                    news_memo = get_news_ai_analysis(symbol, news_text)
                    
                    final_summary = get_final_ai_summary(symbol, tech_memo, reddit_memo, news_memo)
                    
                    # Wrap AI response in the styled box
                    st.markdown(f"""
                        <div class="ai-box">
                            {final_summary}
                        </div>
                    """, unsafe_allow_html=True)

        except Exception as e:
            st.error(f"System Error: {e}")