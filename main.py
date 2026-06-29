import string
import statistics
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

def main():
    parser = argparse.ArgumentParser(description="Tokopedia marketplace scraper using Playwright.")

    parser.add_argument("input", type=str, help="Path to the text file containing keywords.")
    parser.add_argument("--block-keywords", type=str, help="Path to a text file containing blocked keywords.")
    parser.add_argument("--output", type=str, help="Path (not file) for exporting the scraped data.")
    arguments = parser.parse_args()

    search_keywords = []
    scraped_data = {}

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
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.set_extra_http_headers({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        base_url = "https://www.tokopedia.com"
        
        for keyword in search_keywords:
            current_search_url = f"{base_url}/search?q={convert_to_search_query(keyword)}"
            print(f"Searching for {keyword}")
            page.goto(current_search_url)
            
            try:
                page.locator("div[data-ssr=\"resultHeaderSRPSSR\"]") # wait until results are ready
                print(f"   Page ready.")

                page.hover('div[data-testid="divSRPContentProducts"]')
                while page.locator('div[data-testid="divSRPContentProducts"] div.IOLazyloading').count() > 3:
                    page.mouse.wheel(0, 500)
            except TimeoutError:
                print("Timed out. Retrying...")
                page.goto(current_search_url)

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

            if scraped_data[keyword]:
                prices = [format_price(item["price"]) for item in scraped_data[keyword]]
                median = statistics.median(prices)
                print(f"   Price median: Rp{median:,}")
            else:
                print("   No valid listings retained for median calculation.")
            print("")
            page.wait_for_timeout(500)

        browser.close()

if __name__ == "__main__":
    main()