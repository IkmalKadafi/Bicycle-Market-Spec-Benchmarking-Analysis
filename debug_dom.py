import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

print("Memulai test DOM dump...")
opts = Options()
opts.add_argument("--start-maximized")
opts.add_argument('--disable-blink-features=AutomationControlled')
opts.add_experimental_option("excludeSwitches", ["enable-automation"])
opts.add_experimental_option('useAutomationExtension', False)

driver = webdriver.Chrome(options=opts)
driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

try:
    print("Testing Shopee...")
    driver.get("https://shopee.co.id/search?keyword=sepeda")
    time.sleep(8)
    with open("shopee_debug.html", "w", encoding="utf-8") as f:
        f.write(driver.page_source)
        
    print("Testing Tokopedia...")
    driver.get("https://www.tokopedia.com/search?st=product&q=sepeda")
    time.sleep(8)
    with open("tokped_debug.html", "w", encoding="utf-8") as f:
        f.write(driver.page_source)

finally:
    driver.quit()
    print("Selesai.")
