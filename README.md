# Tokopedia Price Scraper
A command-line tool made using Python that scrapes product listings from Tokopedia, filters out price outliers using [IQR](https://en.wikipedia.org/wiki/Interquartile_range), and exports a summary to CSV. This Project is useful for quick market price research across multiple product keywords and for tracking price trends over time.

## Features

- Scrapes product title, price, store name, and location from Tokopedia search results
- Filters price outliers using the interquartile range (IQR) method
- Supports a keyword blocklist to skip irrelevant listings
- Exports a cleaned summary (median, mean, counts) to a timestamped CSV file

## Requirements

- Python 3.10+
- Google Chrome installed
- Dependencies:
```bash
pip install playwright
```

For the visualizer (`visualizer.py`):

```bash
pip install matplotlib pandas
```

## Usage

```bash
python tokopedia_scraper.py <keywords_file> [options]
```

### Arguments
| Argument | Description |
|---|---|
| `input` | Path to a `.txt` file containing search keywords, one per line |
| `--block-keywords` | Path to a `.txt` file containing words to exclude from results, one per line |
| `--headed` | Run browser with GUI visible (useful for debugging) |
| `--output`, `-o` | Directory path to save the output CSV file |

## Examples

Basic search:
```bash
python tokopedia_scraper.py AM4CustomPC.txt
```
 
With blocklist and CSV export:
```bash
python tokopedia_scraper.py AM4CustomPC.txt --block-keywords blockedKeywordsPC.txt -o ./results
```
 
With visible browser:
```bash
python tokopedia_scraper.py AM4CustomPC.txt --block-keywords blockedKeywordsPC.txt --headed -o ./results
```
 
### Example Input File
 
**`AM4CustomPC.txt`** - one search keyword per line:
```
Ryzen 7 5700x
MSI B550M PRO Wifi mATX
ADATA XPG DDR4 32GB (16GBX2) 3200MHZ
XFX Swift AMD Radeon RX 9060 XT
Klevv CRAS C910
Montech Air 100
ID-COOLING SE-214-XT V2
MSI MAG A750GL
```

**`blockedKeywordsPC.txt`** (optional) - one word per line. Any listing whose title contains a blocklisted word (case-insensitive) is skipped:
```
PC
Gaming PC
PC Gaming
Build
```

> Blocked keyword matching is boundary-sensitive, meaning 'PC' won't match 'PCIe'.

### Example Output
Printed to terminal per keyword, e.g.:
```
Searching for mechanical keyboard
   Page ready.
   Found 48 listings.
   Outliers Count: 3
   Cleaned mean  : Rp450,000
   Cleaned median: Rp425,000
```
Or if `--output` is specified, a csv will be written to the target directory with a timestamp:
```
keywords_20250629_143021.csv
```

CSV columns:
 
| Column | Description |
|---|---|
| Keyword | The search keyword |
| Total Found | Total listings scraped |
| Outliers Removed | Number of prices removed by IQR filtering |
| Cleaned Count | Remaining listings after filtering |
| Cleaned Median | Median price of cleaned results |
| Cleaned Average | Mean price of cleaned results |

> The output CSV filename appends a timestamp to the input name. Example: an `--input` of `KeyboardsKeyword` yields `KeyboardsKeyword_<timestamp>.csv`.

## Visualizer

`visualizer.py` reads all CSVs matching a given prefix and plots median price trends over time.
 
```bash
python visualizer.py <input_prefix> [options]
```

### Arguments
 
| Argument | Description |
|---|---|
| `input` | Path prefix for CSV files to visualize (e.g. `output/AM4CustomPC`). Matches all files of the form `<prefix>_<timestamp>.csv` in the same directory. |
| `--total` | Add a total price line (sum of all keyword medians) to the chart |
| `--save`, `-s` | Save the figure as a `.png` to the same directory as the input CSVs |
| `--interval` | Interval between date labels on the x-axis (default: `1`) |

## How Outlier Filtering Works
 
Prices are filtered using the [IQR method](https://en.wikipedia.org/wiki/Interquartile_range):
 
- Compute Q1 and Q3 from all scraped prices
- Remove any price outside `[Q1 − 1.5*IQR, Q3 + 1.5*IQR]`
- Requires at least 4 data points; skips filtering otherwise.

This removes extreme listings (e.g. single units sold at bulk pricing, or suspiciously cheap bundles) to give a more representative market price.

---

### Disclaimer
This tool is intended for personal and educational use only. Please use responsibly.

Please refer to the official [Tokopedia Terms and Conditions](https://www.tokopedia.com/terms?lang=en) for more information.

### Notes

- The scraper uses Playwright with a Chromium/Chrome channel.
- HTTP/2 is disabled and automation signals are suppressed via browser launch flags.
- A short delay (`750ms`) is added between keyword searches to be gentle on the server.
- Results for a keyword are silently skipped in the CSV if all prices are removed by IQR filtering.
