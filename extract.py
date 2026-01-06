import pandas as pd
import requests
import argparse
import sys
from bs4 import BeautifulSoup
import io
import os
import re


def get_monthly_summary(year, month, local_file=None):
    """
    Fetches the summary table (Resum de la taula) for Estellencs station and saves it to a CSV.
    If local_file is provided, uses it instead of fetching from the web.
    """
    url = f"http://www.balearsmeteo.com/estellencs/gw/statistic/rapports-mensuels.php?fichier={year}%2F{month:02d}%2F{year}_{month:02d}_NOAA"
    html = None
    try:
        if local_file:
            # Try reading HTML from local file with utf-8, fallback to latin-1
            try:
                with open(local_file, 'r', encoding='utf-8') as f:
                    html = f.read()
            except UnicodeDecodeError:
                with open(local_file, 'r', encoding='latin-1') as f:
                    html = f.read()
        else:
            response = requests.get(url)
            response.encoding = response.apparent_encoding or 'utf-8'
            try:
                html = response.text
                html.encode('utf-8')  # Try encoding to check if it's valid utf-8
            except UnicodeDecodeError:
                html = response.content.decode('latin-1')

        soup = BeautifulSoup(html, 'html.parser')
        # Find the summary table by caption text
        caption_text = f"Resum de la taula de {soup.find('caption').text.split('de ')[-1]}" if soup.find('caption') else None
        summary_table = None
        for table in soup.find_all('table'):
            caption = table.find('caption')
            if caption and f"Resum de la taula de" in caption.text:
                summary_table = table
                break
        if not summary_table:
            print(f"No summary table found for {month}/{year} at {url}")
            return
        # Print the raw HTML of the summary table for inspection
        print('DEBUG: Raw summary table HTML:')
        print(str(summary_table))
        df = pd.read_html(io.StringIO(str(summary_table)), decimal=',', thousands='.')[0]
        print('DEBUG: DataFrame immediately after reading from HTML:')
        print(df)
        # Skip the first two header rows
        df = df.iloc[2:].reset_index(drop=True)
        # Rename columns to match required headers
        df.columns = [
            'Dia',
            'Temperatura minima',
            'Temperatura màxima',
            'Temperatura mitjana',
            'Velocitat ràfegues vent',
            'Sector vent',
            'Pluja'
        ]
        # Split 'Velocitat ràfegues vent' into 'Velocitat vent' and 'Velocitat ràfegues'
        def split_velocitat(val):
            match = re.match(r"([\d.,]+\s*km/h)\s*\(([^)]+)\)", str(val))
            if match:
                return match.group(1), match.group(2)
            return val, ''
        df[['Velocitat vent', 'Velocitat ràfegues']] = df['Velocitat ràfegues vent'].apply(lambda x: pd.Series(split_velocitat(x)))
        # Reorder columns and drop the old one
        df = df[['Dia', 'Temperatura minima', 'Temperatura màxima', 'Temperatura mitjana', 'Velocitat vent', 'Velocitat ràfegues', 'Sector vent', 'Pluja']]
        # Define data_columns for use in debug and filtering
        data_columns = [
            'Temperatura minima',
            'Temperatura màxima',
            'Temperatura mitjana',
            'Velocitat vent',
            'Velocitat ràfegues',
            'Sector vent',
            'Pluja'
        ]
        # Print the values of the data columns for all rows after cleaning (before filtering)
        print('DEBUG: Data columns for all rows after cleaning (before filtering):')
        for idx, row in df.iterrows():
            print(f"Row {idx} Dia {row['Dia']}: {[row[col] for col in data_columns]}")
        # Keep rows where at least one data column (excluding 'Dia') contains a digit (real data)
        mask = df.apply(lambda row: any(re.search(r'\d', str(row[col])) for col in data_columns), axis=1)
        df = df[mask].reset_index(drop=True)
        # Only keep rows where 'Dia' is a two-digit number
        df = df[df['Dia'].astype(str).str.match(r'\d{2}')]
        print('DEBUG: DataFrame shape after filtering:', df.shape)
        print(df)
        if df.empty:
            print(f"No real data found for {year}/{month} at {url}. CSV not updated.")
            return
        # Remove units from numeric columns BEFORE any debug print or CSV output
        def remove_units(val):
            if pd.isna(val):
                return val
            match = re.search(r"[-+]?[0-9]*\.?[0-9]+", str(val).replace(",", "."))
            return float(match.group(0)) if match else val
        for col in ['Temperatura minima', 'Temperatura màxima', 'Temperatura mitjana', 'Velocitat vent', 'Velocitat ràfegues', 'Pluja']:
            df[col] = df[col].apply(remove_units)
        # Add 'Any' (year) and 'Mes' (month) columns at the start before renaming
        df.insert(0, 'Mes', month)
        df.insert(0, 'Any', year)
        # Rename columns to final required names
        df.columns = [
            'Any',
            'Mes',
            'Dia',
            'Temperatura minima (°C)',
            'Temperatura màxima (°C)',
            'Temperatura mitjana (°C)',
            'Velocitat vent (km/h)',
            'Velocitat ràfegues (km/h)',
            'Sector vent',
            'Pluja (mm)'
        ]
        # Output file
        out_filename = "pluja_estellencs.csv"
        # If file exists, append without duplicating year/month
        if os.path.exists(out_filename):
            existing = pd.read_csv(out_filename)
            # Remove any existing rows for this year/month
            existing = existing[~((existing['Any'] == df['Any'][0]) & (existing['Mes'] == df['Mes'][0]))]
            combined = pd.concat([existing, df], ignore_index=True)
            combined.to_csv(out_filename, index=False)
        else:
            df.to_csv(out_filename, index=False)
        print(f"Successfully exported summary table to: {out_filename}")
        print(df.head())
        print('DEBUG: DataFrame after removing units:')
        print(df)
        return
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract Estellencs summary table for a given year and month."
    )
    parser.add_argument('year', type=int, help='Year (e.g. 2025)')
    parser.add_argument('month', type=int, help='Month (1-12)')
    parser.add_argument('--local_file', type=str, default=None, help='Optional local HTML file to parse')
    args = parser.parse_args()
    get_monthly_summary(args.year, args.month, args.local_file)


if __name__ == "__main__":
    main()