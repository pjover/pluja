import pandas as pd
import argparse
import os

def main():
    parser = argparse.ArgumentParser(description="Generate quadern.md for rainy days in a given month and year.")
    parser.add_argument('year', type=int, help='Year (e.g. 2025)')
    parser.add_argument('month', type=int, help='Month (1-12)')
    args = parser.parse_args()

    # Use absolute path for CSV file
    csv_file = os.path.join(os.path.dirname(__file__), 'pluja_estellencs.csv')
    print(f"Using CSV file at: {csv_file}")
    csv_file = os.path.abspath(csv_file)
    if not os.path.exists(csv_file):
        print(f"CSV file '{csv_file}' not found.")
        return
    df = pd.read_csv(csv_file)
    # Filter for the requested year and month
    df = df[(df['Any'] == args.year) & (df['Mes'] == args.month)]
    # Only keep days with rain > 0
    df = df[df['Pluja (mm)'] > 0]
    # Sort by day descending (newest first)
    df = df.sort_values(by='Dia', ascending=False)
    # Write markdown entries
    quadern_path = os.path.join(os.path.dirname(__file__), 'quadern.md')
    quadern_path = os.path.abspath(quadern_path)
    print(f"Writing quadern.md to: {quadern_path}")
    with open(quadern_path, "w", encoding="utf-8") as f:
        for _, row in df.iterrows():
            # Format date as YYMMDD
            date_str = f"{str(row['Any'])[2:]}{str(row['Mes']).zfill(2)}{str(row['Dia']).zfill(2)}"
            f.write(f"## {date_str} Pluja\n\n- Pluja (mm): {row['Pluja (mm)']}\n\n\n")

if __name__ == "__main__":
    main()
