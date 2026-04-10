import requests
import pandas as pd
import time

def scrape_shopee(keyword, limit=50):
    """
    Fungsi untuk melakukan scraping data sepeda dari Shopee melalui API publik mereka.
    Sesuai dengan referensi teknik yang sering digunakan (mengambil data JSON dari endpoint search).
    """
    print(f"Memulai scraping Shopee untuk keyword: {keyword}")
    
    # Endpoint Shopee API untuk pencarian barang
    url = "https://shopee.co.id/api/v4/search/search_items"
    
    params = {
        "by": "relevancy",
        "keyword": keyword,
        "limit": limit,
        "newest": 0,
        "order": "desc",
        "page_type": "search",
        "scenario": "PAGE_GLOBAL_SEARCH",
        "version": 2
    }
    
    # Headers sangat penting agar request tidak diblokir oleh Shopee
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json",
        "Referer": "https://shopee.co.id/"
    }

    try:
        response = requests.get(url, params=params, headers=headers)
        
        # Mengecek apakah status request sukses (200 OK)
        if response.status_code != 200:
            print(f"Gagal mengambil data. Status Code: {response.status_code}")
            return None
            
        data = response.json()
        items = data.get("items", [])
        
        results = []
        for item in items:
            item_info = item.get("item_basic", {})
            if not item_info:
                continue
                
            # Mengekstrak informasi dari JSON
            product_name = item_info.get("name")
            # Harga Shopee biasanya dikali 100000 di API-nya
            price_current = item_info.get("price", 0) / 100000 
            total_sold = item_info.get("historical_sold", 0)
            stock = item_info.get("stock", 0)
            shop_location = item_info.get("shop_location", "Unknown Region")
            rating = item_info.get("item_rating", {}).get("rating_star", 0)
            review_count = item_info.get("item_rating", {}).get("rating_count", [0])[0]
            shop_id = item_info.get("shopid")
            item_id = item_info.get("itemid")
            official_store = "Yes" if item_info.get("is_official_shop", False) else "No"
            
            # Normalisasi Kategori Dasar
            category = "General"
            if "mtb" in product_name.lower():
                category = "MTB"
            elif "road" in product_name.lower():
                category = "Road Bike"
            elif "gravel" in product_name.lower():
                category = "Gravel"
                
            results.append({
                "Platform": "Shopee",
                "Product_Name": product_name,
                "Category": category,
                "Price_Current": price_current,
                "Total_Sold": total_sold,
                "Stock_Status": stock,
                "Region": shop_location,
                "Rating_Avg": round(rating, 2),
                "Review_Count": review_count,
                "Official_Store_Status": official_store,
                "URL": f"https://shopee.co.id/product/{shop_id}/{item_id}"
            })
            
        df = pd.DataFrame(results)
        print(f"Berhasil mengekstrak {len(df)} produk.")
        return df

    except Exception as e:
        print(f"Terjadi kesalahan: {e}")
        return None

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
    
    # Gabungkan semua keyword
    keywords = brand_keywords + category_keywords + spec_keywords + niche_keywords
    
    all_data = []
    for kw in keywords:
        df_result = scrape_shopee(kw, limit=20)
        if df_result is not None:
            all_data.append(df_result)
        time.sleep(2) # Jeda agar tidak terkena rate limit
        
    if all_data:
        final_df = pd.concat(all_data, ignore_index=True)
        # Export ke format yang siap diimpor ke Looker Studio
        final_df.to_csv("shopee_market_data.csv", index=False)
        print("Data berhasil disimpan ke shopee_market_data.csv")
