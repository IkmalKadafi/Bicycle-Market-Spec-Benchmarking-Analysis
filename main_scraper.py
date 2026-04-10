# -*- coding: utf-8 -*-
"""
Main Scraper Runner - Bicycle Market Spec Benchmarking
Menginisialisasi satu instance Selenium WebDriver dan menggunakannya
untuk scraping Tokopedia.

Teknik anti-deteksi diadaptasi dari market_intel_scraper.py yang sudah proven.
"""

import pandas as pd
import time
import random
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# Import fungsi scraper
from tokopedia_scraper import scrape_tokopedia


def create_driver(headless=False):
    """
    Membuat instance WebDriver Chrome dengan anti-deteksi maksimal.
    Diadaptasi dari market_intel_scraper.py (proven bekerja).
    """
    opts = Options()

    if headless:
        opts.add_argument("--headless=new")

    opts.add_argument("--start-maximized")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--lang=id-ID")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )

    # Selenium >= 4.6: Selenium Manager built-in (otomatis download ChromeDriver)
    driver = webdriver.Chrome(options=opts)

    # Sembunyikan tanda WebDriver dari JavaScript
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"},
    )

    return driver


if __name__ == "__main__":
    # ---- Daftar Keyword -------------------------------------------------------
    # Brand x Category (Brand-Category Cross)
    brand_category_keywords = [
        "Sepeda MTB Polygon", "Sepeda MTB United", "Sepeda MTB Thrill",
        "Sepeda MTB Pacific", "Sepeda MTB Genio",
        "Sepeda Balap Polygon", "Road Bike United", "Road Bike Element",
        "Road Bike Pacific", "Sepeda Balap Thrill",
        "Sepeda Lipat United", "Sepeda Lipat Pacific", "Sepeda Lipat Element",
        "Seli Polygon", "Sepeda Lipat Exotic",
        "Sepeda Gravel United", "Sepeda Gravel Polygon",
        "Sepeda Hybrid Pacific", "Sepeda Commuter Genio",
    ]

    # Frame Focus
    frame_keywords = [
        "Sepeda MTB Carbon",
        "Road Bike Carbon Disc Brake",
        "Sepeda Lipat Alloy Ringan",
        "Sepeda Gravel Chromoly",
    ]

    # Groupset Focus
    groupset_keywords = [
        "Sepeda MTB Shimano Deore",
        "Road Bike Shimano 105",
        "Sepeda Lipat 10 Speed",
        "Sepeda MTB 1x12 Speed",
        "Sepeda Gravel Shimano GRX",
    ]

    # Brake System Focus
    brake_keywords = [
        "Sepeda Gunung Hydraulic Brake",
        "Road Bike Rim Brake",
        "Sepeda Lipat Disc Brake",
    ]

    # Women & Kids
    women_kids_keywords = [
        "Sepeda MTB Wanita",
        "Ladies Mountain Bike",
        "Sepeda Balap Anak",
        "Sepeda Lipat Anak",
    ]

    # E-Bike
    ebike_keywords = [
        "Sepeda Listrik MTB",
        "E-MTB",
        "Sepeda Lipat Elektrik",
        "E-City Bike",
    ]

    # Usage Specific
    usage_keywords = [
        "Sepeda Touring",
        "Sepeda Balap Endurance",
        "Sepeda MTB Trail Full Suspension",
        "Sepeda Lipat Murah 2 Jutaan",
        "Sepeda MTB High-End",
        "Road Bike Entry Level",
        "Sepeda Balap di bawah 10 Juta",
    ]

    # Gabungkan SEMUA keyword tanpa filter
    all_keywords = (
        brand_category_keywords
        + frame_keywords
        + groupset_keywords
        + brake_keywords
        + women_kids_keywords
        + ebike_keywords
        + usage_keywords
    )

    # --- TIPS: Untuk testing cepat, nyalakan baris bawah ---
    # all_keywords = all_keywords[:3]

    # ── Inisialisasi Driver ───────────────────────────────────────
    print("Mempersiapkan Google Chrome Driver...")
    print("(Selenium Manager akan otomatis mendownload ChromeDriver yang sesuai)\n")

    # Set headless=True jika ingin browser berjalan di background
    driver = create_driver(headless=False)

    all_market_data = []
    total_kw = len(all_keywords)

    print(f"Mulai mengeksekusi {total_kw} keyword dari Tokopedia...\n")
    print("=" * 70)

    try:
        for idx, kw in enumerate(all_keywords, 1):
            print(f"\n{'='*70}")
            print(f"  [{idx}/{total_kw}] Keyword: '{kw}'")
            print(f"{'='*70}")

            # Scrape Tokopedia
            try:
                df_tokopedia = scrape_tokopedia(driver, kw, limit=20)
                if df_tokopedia is not None and not df_tokopedia.empty:
                    all_market_data.append(df_tokopedia)
                    print(f"   [Tokopedia] +{len(df_tokopedia)} produk")
            except Exception as e:
                print(f"   [Tokopedia] GAGAL: {e}")

            # Jeda acak antar keyword (anti-deteksi)
            delay = random.uniform(3.0, 6.0)
            time.sleep(delay)

    except KeyboardInterrupt:
        print("\nDihentikan paksa oleh pengguna (Ctrl+C).")

    finally:
        print("\nSelesai memproses. Menutup Browser...")
        driver.quit()

    # Post-Processing & Export
    if all_market_data:
        master_df = pd.concat(all_market_data, ignore_index=True)

        print(f"\nTotal akumulasi produk yang di-scrape: {len(master_df)}")

        # Deduplikasi berdasarkan URL
        master_df.drop_duplicates(subset=["URL"], keep="first", inplace=True)
        print(f"Total produk setelah deduplikasi (unik): {len(master_df)}")

        master_df.sort_values(by="Platform", inplace=True)

        excel_filename = "Master_Bicycle_Market_Data.xlsx"
        try:
            master_df.to_excel(excel_filename, index=False)
            print(f"\n[SUKSES] Data disimpan ke: {excel_filename}")
            print(f"Kolom: {list(master_df.columns)}")
        except ModuleNotFoundError:
            csv_filename = "Master_Bicycle_Market_Data.csv"
            master_df.to_csv(csv_filename, index=False)
            print(f"\n[SUKSES] Data disimpan ke: {csv_filename}")
            print("(Install openpyxl untuk format Excel: pip install openpyxl)")
    else:
        print("\nTidak ada data yang berhasil ditarik.")
        print("Tips: Pastikan Google Chrome terinstall dan koneksi internet stabil.")
