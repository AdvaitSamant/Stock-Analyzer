import streamlit as st
import yfinance as yf
import pandas as pd 
from openai import OpenAI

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
    

import streamlit as st
import yfinance as yf
import pandas as pd
from openai import OpenAI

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
                st.subheader("Analyst Memo")
                
                with st.spinner("Compiling analysis..."):
                    ai_response = get_ai_analysis(symbol, metrics, info)
                    
                    # Wrap AI response in the styled box
                    st.markdown(f"""
                        <div class="ai-box">
                            {ai_response}
                        </div>
                    """, unsafe_allow_html=True)

        except Exception as e:
            st.error(f"System Error: {e}")