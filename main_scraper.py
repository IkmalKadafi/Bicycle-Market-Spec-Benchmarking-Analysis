import pandas as pd
import time

# Import fungsi scraper yang sudah dibuat
from shopee_scraper import scrape_shopee
from tokopedia_scraper import scrape_tokopedia

if __name__ == "__main__":
    # 1. Brand-Focused Keywords
    brand_keywords = [
        "Polygon Official Store", "Sepeda Polygon", "United Bike Official", "Sepeda United",
        "Thrill Bicycle", "Sepeda Thrill", "Pacific Bike", "Sepeda Pacific",
        "Genio Bike", "Sepeda Genio", "Element Bike", "Sepeda Element",
        "Trek Bicycle", "Specialized Bike", "Giant Bike"
    ]
    
    # 2. Category-Specific Keywords
    category_keywords = [
        "Sepeda Gunung", "Sepeda MTB XC", "Sepeda MTB Trail", "Sepeda Hardtail",
        "Sepeda Balap", "Road Bike Carbon", "Road Bike Disc Brake", "Endurance Road Bike",
        "Sepeda Lipat", "Seli 20 inch", "Sepeda Lipat Alloy",
        "Sepeda Gravel", "Sepeda Hybrid", "Commuter Bike"
    ]
    
    # 3. Specification-Driven Keywords
    spec_keywords = [
        "Sepeda Frame Carbon", "Sepeda Frame Chromoly",
        "Sepeda 12 Speed", "Sepeda Shimano Deore", "Sepeda Shimano 105", "Sepeda SRAM Eagle",
        "Sepeda Hydraulic Disc Brake"
    ]
    
    # 4. Segment & Niche Keywords
    niche_keywords = [
        "Sepeda Anak Lightweight", "Sepeda Wanita", "Ladies Bike",
        "E-Bike", "Sepeda Listrik Pedal Assist", "Frame Set Sepeda"
    ]
    
    # Gabungkan semua keyword untuk dijalankan
    all_keywords = brand_keywords + category_keywords + spec_keywords + niche_keywords
    
    # --- TIPS: Jika ingin testing saja tanpa memutar semua list yang panjang, nyalakan baris di bawah: ---
    # all_keywords = all_keywords[:2] 
    
    all_market_data = []

    print(f"Mulai mengeksekusi {len(all_keywords)} keyword dari Shopee dan Tokopedia...")

    for kw in all_keywords:
        print(f"\n=== Mengambil data untuk keyword: '{kw}' ===")
        
        # 1. Scrape Shopee
        df_shopee = scrape_shopee(kw, limit=20)
        if df_shopee is not None and not df_shopee.empty:
            all_market_data.append(df_shopee)
            
        time.sleep(2) # Jeda agar tidak terkena rate limit Shopee
        
        # 2. Scrape Tokopedia
        df_tokopedia = scrape_tokopedia(kw, limit=20)
        if df_tokopedia is not None and not df_tokopedia.empty:
            all_market_data.append(df_tokopedia)
            
        time.sleep(3) # Jeda lebih lama untuk Tokopedia agar aman dari bot-block

    # Pengecekan setelah loop selesai
    if all_market_data:
        # Menggabungkan semua list DataFrame menjadi satu DataFrame master
        master_df = pd.concat(all_market_data, ignore_index=True)
        
        print(f"\nTotal akumulasi produk yang di-scrape: {len(master_df)}")
        
        # Hapus duplikat produk berjaga-jaga bila satu produk muncul di 2 keyword berbeda
        master_df.drop_duplicates(subset=['URL'], keep='first', inplace=True)
        print(f"Total produk setelah deduplikasi (unik): {len(master_df)}")
        
        # Mengurutkan berdasarkan Platform untuk kerapian
        master_df.sort_values(by="Platform", inplace=True)
        
        # Menyimpan DataFrame ke dalam format Excel (.xlsx)
        excel_filename = "Master_Bicycle_Market_Data.xlsx"
        
        try:
            master_df.to_excel(excel_filename, index=False)
            print(f"\n[SUKSES] Semua data berhasil digabungkan dan disimpan ke: {excel_filename}")
        except ModuleNotFoundError:
            print("\n[INFO] Kamu perlu meng-install 'openpyxl' untuk menyimpan ke format Excel. Jalankan: pip install openpyxl")
    else:
        print("\nTidak ada data yang berhasil ditarik.")
