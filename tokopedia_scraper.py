import string
import statistics
import os
from datetime import datetime
import csv
import argparse
from playwright.sync_api import sync_playwright

def convert_to_search_query(text: str) -> str:
    return text.replace(' ', '+')

def format_price(price_txt:str) -> int:
    price_txt_cleaned = price_txt.removeprefix('Rp').replace('.', '')
    return int(price_txt_cleaned)

def in_blocked_keywords(title: str, blocked_keywords: list) -> bool:
    title = title.lower()
    for punct in string.punctuation:
        title = title.replace(punct, " ")
        
    title_words = set(title.split())
    for blocked in blocked_keywords:
        if blocked in title_words:
            return True
    return False

def filter_prices_by_iqr(prices: list[int]) -> tuple:
    if len(prices) < 4:
        return prices, 0
    
    q1, _, q3 = statistics.quantiles(prices, n=4)
    iqr = q3-q1

    lower_bound = q1 - (1.5*iqr)
    upper_bound = q3 + (1.5*iqr)

    cleaned_prices = [p for p in prices if lower_bound <= p <= upper_bound]
    return cleaned_prices, len(prices) - len(cleaned_prices)

def export_to_csv(target_dir: str, csv_filename: str, results: list) -> None:
    HEADER_MAPPING = {
        "keyword": "Keyword",
        "total_found": "Total Found",
        "outliers_count": "Outliers Removed",
        "cleaned_count": "Cleaned Count",
        "cleaned_median": "Cleaned Median",
        "cleaned_mean": "Cleaned Average"
    }
    headers = list(HEADER_MAPPING.values())

    if not os.path.exists(target_dir):
        os.makedirs(target_dir, exist_ok=True)

    csv_path = os.path.join(target_dir, csv_filename)
    try:
        with open(csv_path, mode='w', newline='', encoding='utf-8') as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=headers)
            writer.writeheader()
            translated_results = [
                {HEADER_MAPPING[key]: value for key, value in row.items() if key in HEADER_MAPPING}
                for row in results
            ]
            writer.writerows(translated_results)
        print(f"\nSummary data written to: {csv_path}")
    except Exception as e:
        print(f"\nFailed to write CSV file: {e}")

def main():
    parser = argparse.ArgumentParser(description="Tokopedia marketplace scraper using Playwright.")

    parser.add_argument("input", type=str, help="Path to the text file containing keywords.")
    parser.add_argument("--block-keywords", type=str, help="Path to a text file containing blocked keywords.")
    parser.add_argument("--headed", action="store_true", help="Run the browser with the graphical user interface (GUI) visible.")
    parser.add_argument("--output", "-o", type=str, help="Path (not file) for exporting the scraped data.")
    arguments = parser.parse_args()

    search_keywords = []
    scraped_data = {}
    results = []

    print("Search Keywords: ")
    with open(arguments.input) as input_file:
        for i, keyword in enumerate(input_file):
            keyword = keyword.strip()
            search_keywords.append(keyword)
            scraped_data[keyword] = []
            print(f"{i+1}. {keyword}")
    print("\n")

    blocked_keywords = []
    if arguments.block_keywords:
        print("Blocked Keywords: ")
        with open(arguments.block_keywords) as blocked_keyword_file:
            for keyword in blocked_keyword_file:
                keyword = keyword.strip().lower()
                blocked_keywords.append(keyword)
                print(keyword, end=", ")
        print("\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not arguments.headed, channel="chrome", args=["--disable-http2", "--disable-blink-features=AutomationControlled"])
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1031},
            locale="id-ID",
            timezone_id="Asia/Jakarta"
        )
        page = context.new_page()
        base_url = "https://www.tokopedia.com"
        
        for keyword in search_keywords:
            current_search_url = f"{base_url}/search?q={convert_to_search_query(keyword)}"
            print(f"Searching for {keyword}")

            try:
                page.goto(current_search_url, wait_until="domcontentloaded")
                page.locator("div[data-ssr=\"resultHeaderSRPSSR\"]") # wait until results are ready
                print(f"   Page ready.")

                page.hover('div[data-testid="divSRPContentProducts"]')
                while page.locator('div[data-testid="divSRPContentProducts"] div.IOLazyloading').count() > 3:
                    page.mouse.wheel(0, 500)
            except Exception as e:
                print(f"   Request failed for {keyword}: {e}")
                results.append({
                    "keyword": keyword,
                    "total_found": 0,
                    "outliers_count": 0,
                    "cleaned_count": 0,
                    "cleaned_median": None,
                    "cleaned_mean": None
                })
                continue

            listing_cards = page.locator('div[data-testid="divSRPContentProducts"] a')
            listing_cards_count = listing_cards.count()
            print(f"   Found {listing_cards_count} listings.")
            for i in range(listing_cards_count):
                card = listing_cards.nth(i)
                info = card.locator("> div > div:nth-child(2)")

                title = info.locator("> div:nth-child(1) span").text_content()
                price = info.locator("> div:nth-child(2) div").first.text_content()
                store = info.locator("span.flip").first.text_content()
                location = info.locator("span.flip").last.text_content()
                
                # print(title, price, store, location, "\n")
                if not (title and price): continue
                if in_blocked_keywords(title, blocked_keywords):
                    print(f"   Skipping listing \"{title.strip()}\"")
                    continue

                scraped_data[keyword].append({
                    "title": title,
                    "price": price,
                    "store": store,
                    "location": location
                })

            # clean using iqr
            total_found, outlier_count, cleaned_count, cleaned_median, cleaned_mean = 0, 0, 0, None, None
            if scraped_data[keyword]:
                prices = [format_price(item["price"]) for item in scraped_data[keyword]]
                cleaned_prices, outlier_count = filter_prices_by_iqr(prices)
                total_found = len(prices)
                cleaned_count = len(cleaned_prices)

                if cleaned_prices: 
                    cleaned_mean = round(statistics.mean(cleaned_prices))
                    cleaned_median = round(statistics.median(cleaned_prices))
                    print(f"   Outliers Count: {outlier_count}")
                    print(f"   Cleaned mean  : Rp{cleaned_mean:,}")
                    print(f"   Cleaned median: Rp{cleaned_median:,}")
                else:
                    print(f"   Error: IQR Filtering cleared all data points.")
            else:
                print("   No valid listings retained for calculation.")

            results.append({
                "keyword": keyword,
                "total_found": total_found,
                "outliers_count": outlier_count,
                "cleaned_count": cleaned_count,
                "cleaned_median": cleaned_median,
                "cleaned_mean": cleaned_mean
            })
            print("")
            page.wait_for_timeout(750)

        browser.close()

    # export csv
    if arguments.output and results:
        file_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        input_file_name = os.path.splitext(os.path.basename(arguments.input))[0]
        csv_filename = f"{input_file_name}_{file_timestamp}.csv"
        export_to_csv(arguments.output, csv_filename, results)

if __name__ == "__main__":
    main()