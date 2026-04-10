# -*- coding: utf-8 -*-
import pandas as pd
import time
import re
import os
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# --- CONFIGURATION ---
INPUT_FILE = "Master_Bicycle_Market_Data.xlsx"
OUTPUT_FILE = "Master_Bicycle_Market_Data_with_Location.xlsx"

def create_driver():
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--start-maximized")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
    driver = webdriver.Chrome(options=opts)
    return driver

def _extract_location(driver, url):
    """Fungsi spesifik untuk menarik Lokasi Toko / Wilayah dari URL."""
    try:
        driver.get(url)
        # Tunggu load sebentar
        time.sleep(3)
        # Scroll sedikit
        driver.execute_script("window.scrollBy(0, 500);")
        time.sleep(1)

        soup = BeautifulSoup(driver.page_source, "lxml")
        source_code = driver.page_source

        # 1. Cari via data shop city di dalam cache script GraphQL (paling akurat untuk Tokopedia)
        match1 = re.search(r'"shop"\s*:\s*\{[^}]*"city"\s*:\s*"([^"]+)"', source_code)
        if match1:
            return match1.group(1)
            
        match2 = re.search(r'"shopLocation"\s*:\s*"([^"]+)"', source_code)
        if match2:
            return match2.group(1)

        # 2. Cari dari info pengiriman di halaman "Dikirim dari Kota/Kab"
        for p in soup.find_all(['p', 'span', 'b', 'div']):
            text = p.get_text(strip=True)
            if 'Dikirim dari' in text:
                b_tag = p.find_next('b') or p.find('b')
                if b_tag:
                    return b_tag.get_text(strip=True)
                clean = text.replace('Dikirim dari', '').strip()
                if len(clean) < 30 and len(clean) > 3:
                    return clean

        # 3. Terakhir, jika Shopee (walaupun data skrg mungkin banyak Tokped)
        if 'shopee' in url:
            for el in soup.find_all("div"):
                text = el.get_text(strip=True)
                if text.startswith("Dikirim Dari"):
                    # Biasanya child element memuat kota
                    sibling = el.find_next_sibling()
                    if sibling:
                        return sibling.get_text(strip=True)

        return "Unknown"
    except Exception as e:
        print(f"Error extracting {url}: {e}")
        return "Error"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"File {INPUT_FILE} tidak ditemukan!")
        # Fallback ke CSV jika excel tidak ada
        if os.path.exists(INPUT_FILE.replace(".xlsx", ".csv")):
            print("Mencoba membaca format .csv...")
            df = pd.read_csv(INPUT_FILE.replace(".xlsx", ".csv"))
        else:
            return
    else:
        df = pd.read_excel(INPUT_FILE)
    
    print(f"Total baris data: {len(df)}")
    
    # Pastikan ada kolom Lokasi_Toko
    if 'Lokasi_Toko' not in df.columns:
        if 'Region' in df.columns:
            df.rename(columns={'Region': 'Lokasi_Toko'}, inplace=True)
        else:
            df['Lokasi_Toko'] = "Unknown"
            
    print("Mempersiapkan browser...")
    driver = create_driver()
    
    # Deteksi mana yang belum ada lokasinya atau masih "Unknown" / "N/A"
    try:
        for idx, row in df.iterrows():
            url = str(row['URL'])
            current_loc = str(row['Lokasi_Toko'])
            
            # Jika udah ada lokasi valid, kita skip saja biar hemat waktu
            if current_loc and current_loc not in ["Unknown", "N/A", "nan", "Error", "None", ""]:
                continue
                
            if "http" not in url:
                continue

            print(f"[{idx+1}/{len(df)}] Mengambil lokasi untuk: {url[:60]}...")
            loc = _extract_location(driver, url)
            
            print(f"  -> Ditemukan lokasi: {loc}")
            df.at[idx, 'Lokasi_Toko'] = loc
            
            # Save data secara inkremental setiap 10 data
            if idx % 10 == 0:
                df.to_excel(OUTPUT_FILE, index=False)
                
    except KeyboardInterrupt:
        print("\nDihentikan paksa.")
    finally:
        driver.quit()
        
    print("Menyimpan hasil ke file...")
    df.to_excel(OUTPUT_FILE, index=False)
    print(f"Selesai! File disimpan sebagai {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
