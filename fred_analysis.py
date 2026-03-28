import os
import requests
import pandas as pd
from dotenv import load_dotenv
import sqlite3

# 1. Load your API key securely
load_dotenv()
API_KEY = os.getenv('FRED_API_KEY')
BASE_URL = "https://api.stlouisfed.org/fred/series/observations"

def fetch_fred_data(series_id):
    """
    Fetches data from FRED API and returns a cleaned Pandas DataFrame.
    """
    params = {
        "series_id": series_id,
        "api_key": API_KEY,
        "file_type": "json",
        "sort_order": "desc", # Get the most recent data first
        "limit": 12           # Get the last 12 observations (e.g., 1 year of monthly data)
    }

    try:
        response = requests.get(BASE_URL, params=params)
        response.raise_for_status() # This catches 404s, 500s, etc.
        
        data = response.json()
        df = pd.DataFrame(data['observations'])
        
        # Clean the data: Convert types and drop unnecessary columns
        df['date'] = pd.to_datetime(df['date'])
        df['value'] = pd.to_numeric(df['value'], errors='coerce')
        df = df[['date', 'value']].dropna()
        
        return df

    except requests.exceptions.RequestException as e:
        print(f"Error fetching {series_id}: {e}")
        return None

# 2. Execution Layer
if __name__ == "__main__":
    # Define the "VIPs" of Economic Risk
    risk_indicators = {
        "T10Y2Y": "Yield Curve Spread (Recession Risk)",
        "CPIAUCSL": "Consumer Price Index (Inflation)",
        "UNRATE": "Unemployment Rate",
        "MORTGAGE30US": "30-Year Mortgage Rate", # This is the active, weekly series
        "WALCL": "Fed Total Assets (Quantitative Easing/Tightening)"
    }

    all_data = []

    print(f"--- Starting Economic Risk Surveillance ---")

    for series_id, friendly_name in risk_indicators.items():
        print(f"Fetching: {friendly_name} ({series_id})...")
        
        df = fetch_fred_data(series_id)
        
        if df is not None:
            # Get the most recent value
            latest_row = df.iloc[0]
            latest_val = latest_row['value']
            latest_date = latest_row['date'].strftime('%Y-%m-%d')
            
            print(f"  > Latest Value: {latest_val} (as of {latest_date})")
            
            # Store results in a list to look at them all together later
            all_data.append({
                "Indicator": friendly_name,
                "ID": series_id,
                "Date": latest_date,
                "Value": latest_val
            })

    # Display a final summary table
    summary_df = pd.DataFrame(all_data)
    print("\n--- FINAL RISK SUMMARY ---")
    print(summary_df)
    
    # Create a DB 
    if not summary_df.empty:
        print("\n--- Connecting to Database ---")
        
        # 1. Connect to (or create) the database file
        # This creates 'economic_risk.db' in your project folder automatically
        conn = sqlite3.connect('economic_risk.db')
        
        try:
            # 2. Write the DataFrame to a SQL table named 'risk_metrics'
            # if_exists='append' allows you to build a history over time
            summary_df.to_sql('risk_metrics', conn, if_exists='append', index=False)
            print("[SUCCESS] Data written to economic_risk.db")
            
        except Exception as e:
            print(f"[ERROR] Could not write to database: {e}")
            
        finally:
            # 3. Always close the connection
            conn.close()
    else:
        print("[WARNING] No data was collected to save.")