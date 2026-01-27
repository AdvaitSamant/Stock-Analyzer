# Indian Stock Analyzer App

An AI-powered Streamlit web application that provides technical analysis and AI-generated investment memos for Indian stocks listed on the NSE. The application combines locally calculated technical indicators with AI-based reasoning to produce structured, professional insights.

---

## Features

- NSE stock selection (NIFTY 500)
- Technical indicators:
  - 20-Day and 50-Day Simple Moving Averages (SMA)
  - 14-Day Relative Strength Index (RSI)
  - Automatic trend detection (Bullish / Bearish)
- AI-generated investment memo using Liquid LFM 2.5 via OpenRouter
- Clean and professional UI with custom styling
- Cached data loading for improved performance

---

## Tech Stack

- Frontend: Streamlit
- Stock Data: yFinance
- AI Model: liquid/lfm-2.5-1.2b-thinking (OpenRouter)
- Programming Language: Python 3.9+

---

## Secrets Configuration

Create a directory named `.streamlit` in the project root.

Inside it, create a file called `secrets.toml`.

Add the following entry:

OPENROUTER_API_KEY = "your_api_key_here"

Do not commit this file to version control.

---

## Installation

Install the required dependencies:

pip install streamlit yfinance pandas openai

---

## Running the Application

Run the app using Streamlit:

streamlit run app.py

Do not use `python app.py`, as Streamlit secrets will not be loaded in that mode.

---

## AI Analysis Logic

The AI model performs the following steps:

1. Interprets RSI values to identify overbought or oversold conditions
2. Confirms trend direction using moving average alignment
3. Evaluates valuation context using PE ratio and sector information
4. Synthesizes all signals into a final investment conclusion

Final verdicts include:
- BUY
- HOLD
- SELL

---

## Disclaimer

This project is intended strictly for educational and informational purposes.
It does not constitute financial advice. Always conduct independent research before making investment decisions.

---

## Future Enhancements

- Additional indicators such as MACD and Bollinger Bands
- Multi-timeframe technical analysis
- Exportable PDF investment reports
- Portfolio tracking
- News and sentiment analysis integration



