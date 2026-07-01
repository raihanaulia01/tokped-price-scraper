import argparse
import os, glob
import re
import datetime
from collections import defaultdict
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter

def process_files(files: list, use_total: bool) -> tuple:
    print("Processing files: ")

    data = defaultdict(list)
    date_range = []
    for file in files:
        print(os.path.basename(file), end=" | ")
        match = re.search(r'(\d{8}_\d{6})\.csv$', os.path.basename(file))
        if not match:
            print(f"Error parsing date in file {file}")
            continue

        timestamp_str = match.group(1)
        file_date = datetime.datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
        print(file_date)
        date_range.append(file_date.date()) 

        csv_contents = pd.read_csv(file)
        sum = 0
        for keyword, median in zip(csv_contents["Keyword"], csv_contents["Cleaned Median"]):
            data[keyword].append(median)
            sum += median
        if use_total:
            data["Total Price"].append(sum)

    print("")
    return (data, date_range)

def main():
    parser = argparse.ArgumentParser(description="Data visualizer for tokped-price-scraper.")
    parser.add_argument("input", 
                        type=str, 
                        help="Path prefix for CSV files to visualize (e.g. output/KeyboardPrices). "
                             "Matches all files of the form <prefix>_<timestamp>.csv in the same directory.")
    parser.add_argument("--total", action="store_true", help="Add a total price of all keywords in file to the graph.")
    parser.add_argument("--save", "-s", action="store_true", help="Save figure to the csv file's directory")
    parser.add_argument("--interval", type=int, default=1, help="Set interval of dates in the graph.")
    arguments = parser.parse_args()

    files = glob.glob(f"{arguments.input}_*.csv")
    if len(files) == 0:
        print(f"No matching files found in {arguments.input}.")
        return
    
    data, date_range = process_files(files, arguments.total)
    
    days = mdates.drange(date_range[0], date_range[-1] + datetime.timedelta(days=1), datetime.timedelta(days=1))
    fig, ax = plt.subplots(figsize=(12, 6))

    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=arguments.interval))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"Rp{x:,.0f}"))

    for keyword in data:
        if keyword != "Total Price":
            try:
                ax.plot(days, data[keyword], marker='o', label=keyword)
            except ValueError as e:
                print(f"This script currently only supports 1 csv file per day.\nValueError: {e}")
                return

    if arguments.total:
        ax.plot(days, data["Total Price"], marker='o', label="Total Price")

    fig.autofmt_xdate(ha="right")
    ax.set_title("Price Trends Across Files", fontsize=14, pad=15)
    ax.set_xlabel("Timeline", fontsize=12)
    ax.set_ylabel("Cleaned Median Price", fontsize=12)
    ax.grid(True, linestyle='--', alpha=0.5)
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=10, borderaxespad=0)

    plt.tight_layout()

    if arguments.save:
        file_timestamp = datetime.datetime.now().strftime("%Y%m%d")
        parent_dir = os.path.dirname(os.path.abspath(arguments.input))
        basename = os.path.basename(arguments.input)
        plt.savefig(f"{parent_dir}\\figure_{basename}_{file_timestamp}.png")

    plt.show()

if __name__ == "__main__":
    main()

