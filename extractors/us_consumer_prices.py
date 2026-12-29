import pandas as pd
import requests
import ssl
import sys
import urllib3
import warnings
import json
import logging
from urllib3.util.ssl_ import create_urllib3_context
import os
from datetime import datetime
from pathlib import Path
import concurrent.futures
import time

from import_utils import save_dataset, ensure_datasets_dir

# Offline compatibility.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from offline_io import track_run, record_series  # noqa: E402
OFFLINE_ENABLED = True

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.simplefilter(action='ignore', category=FutureWarning)
warnings.filterwarnings("ignore")

class TLSAdapter(requests.adapters.HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context()
        ctx.check_hostname=True
        ctx.verify_mode = ssl.CERT_REQUIRED
        kwargs['ssl_context'] = ctx
        return super(TLSAdapter, self).init_poolmanager(*args, **kwargs)

def get_consumer_prices_data():
    """
    Fetch US consumer prices data from BLS API
    """
    try:
        # Create session with TLS adapter
        session = requests.Session()
        session.mount('https://', TLSAdapter())

        # API configuration
        registration_key = os.getenv('BLS_API_KEY')
        today = datetime.today()
        current_year = int(today.strftime('%Y'))
        
        # List of series IDs to fetch
        series_id_list = [
            'APU0000703112', 'APU0000703311', 'APU0000703613', 'APU0000704111', 
            'APU0000704212', 'APU0000704312', 'APU0000706111', 'APU0000706212', 
            'APU0000FF1101'
        ]
        
        # Background information for each series
        bg = {
            'series id': series_id_list,
            'item': [
                'Ground Beef', 'Round Roast', 'Choice Sirloin Steak', 'Bacon', 
                'Boneless Pork Chops', 'Boneless Hams', 'Whole Chicken, Fresh', 
                'Lef, Bone-in', 'Breast, Boneless'
            ],
            'category': [
                'Beef', 'Beef', 'Beef', 'Pork', 'Pork', 'Pork', 
                'Chicken', 'Chicken', 'Chicken'
            ]
        }
        bg_df = pd.DataFrame(bg)
        
        # Fetch data year by year to avoid BLS API truncation
        headers = {'Content-type': 'application/json'}
        start_year = current_year - 19

        df_list = []
        for year in range(start_year, current_year + 1):
            data = json.dumps({
                'seriesid': series_id_list,
                'startyear': str(year),
                'endyear': str(year),
                'registrationkey': registration_key
            })

            response = session.post(
                'https://api.bls.gov/publicAPI/v2/timeseries/data/',
                data=data,
                headers=headers,
                verify=True
            )

            if response.status_code != 200:
                print(f"Error fetching data for year {year}: {response.status_code}")
                continue

            json_data = json.loads(response.text)

            if 'Results' not in json_data or 'series' not in json_data.get('Results', {}):
                print(f"No results for year {year}, skipping...")
                continue

            for series in json_data['Results']['series']:
                series_id = series['seriesID']
                for item in series['data']:
                    period = item['period']
                    value = item['value']
                    footnotes = ""

                    for footnote in item['footnotes']:
                        if footnote:
                            footnotes = footnotes + footnote['text'] + ','

                    if 'M01' <= period <= 'M12':
                        df_list.append({
                            'series id': series_id,
                            'year': item['year'],
                            'period': period,
                            'value': value,
                            'footnotes': footnotes[0:-1]
                        })

            print(f"Fetched year {year}")
            time.sleep(2)

        if not df_list:
            print("No data was successfully fetched")
            return None

        # Combine all data
        data = pd.DataFrame(df_list)
        
        # Clean and transform data
        data['period'] = data['period'].str[1:]
        data = pd.merge(data, bg_df, on='series id')
        data = data.drop(['series id', 'footnotes'], axis=1)
        data.columns = ['Year', 'Month', 'PricePerPound', 'Item', 'Category']
        data['Date'] = pd.to_datetime(dict(year=data.Year, month=data.Month, day=1))
        
        return data

    except Exception as e:
        print(f"Error in get_consumer_prices_data: {str(e)}")
        return None

# ensure_datasets_dir is now imported from import_utils

def save_data(df):
    """
    Save the processed data to CSV file
    """
    try:
        # Get the datasets directory
        datasets_dir = ensure_datasets_dir()

        # Save data
        save_dataset(df, 'US_CONSUMER_PRICES.csv', index=False)
        print(f"Saved consumer prices data to {datasets_dir / 'US_CONSUMER_PRICES.csv'}")

    except Exception as e:
        print(f"Error saving data: {str(e)}")

def main():
    """
    Main function to run the extractor
    """
    with track_run("us_consumer_prices") as stats:
        print("Starting US consumer prices data extraction...")

        df = get_consumer_prices_data()
        if df is None:
            print("Failed to fetch consumer prices data")
            return

        save_data(df)

        # Compatibility conversion: long-format with dims {item, category}
        df_db = (
            df.assign(
                date=pd.to_datetime(df["Date"]).dt.date,
                value=pd.to_numeric(df["PricePerPound"], errors="coerce"),
                dims=df.apply(lambda r: {"item": r["Item"], "category": r["Category"]}, axis=1),
            )
            .dropna(subset=["value"])
            [["date", "value", "dims"]]
        )
        result = record_series(df_db, series_id="US_CONSUMER_PRICES",
                               run_id=stats["run_id"])
        stats["rows_written"] += result.rows_written
        stats["rows_added"]   += result.rows_added
        stats["rows_revised"] += result.rows_revised
        print("Data extraction completed successfully")


def run():
    main()


if __name__ == "__main__":
    main()