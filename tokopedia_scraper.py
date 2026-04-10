import requests
import pandas as pd
import time

def scrape_tokopedia(keyword, limit=50):
    """
    Fungsi untuk melakukan scraping data sepeda dari Tokopedia.
    Tokopedia menggunakan GraphQL API untuk backend mereka. Script ini menargetkan endpoint tersebut.
    CATATAN: Tokopedia memiliki sistem anti-bot yang cukup kuat. Header tertentu mungkin perlu diganti secara berkala.
    """
    print(f"Memulai scraping Tokopedia untuk keyword: {keyword}")
    
    url = "https://gql.tokopedia.com/graphql/SearchProductQueryV4"
    
    # Payload GraphQL berdasarkan struktur Tokopedia (bisa berubah sewaktu-waktu)
    payload = [{
        "operationName": "SearchProductQueryV4",
        "variables": {
            "params": f"device=desktop&navsource=&ob=23&page=1&q={keyword}&related=true&rows={limit}&safe_search=false&scheme=https&shipping=&source=search&srp_component_id=02.01.00.00&srp_page_id=&srp_page_title=&st=product&start=0&topads_bucket=true&unique_id=&user_addressId=&user_cityId=176&user_districtId=2274&user_id=&user_lat=&user_long=&user_postCode=&user_warehouseId=12210375&variants="
        },
        "query": "query SearchProductQueryV4($params: String!) {\n  ace_search_product_v4(params: $params) {\n    header {\n      totalData\n      totalDataText\n      processTime\n      responseCode\n      errorMessage\n      additionalParams\n      keywordProcess\n      componentId\n      __typename\n    }\n    data {\n      banner {\n        position\n        text\n        imageUrl\n        url\n        componentId\n        trackingOption\n        __typename\n      }\n      backendFilters\n      isQuerySafe\n      ticker {\n        text\n        query\n        componentId\n        trackingOption\n        __typename\n      }\n      redirection {\n        redirectUrl\n        departmentId\n        __typename\n      }\n      related {\n        position\n        trackingOption\n        relatedKeyword\n        otherRelated {\n          keyword\n          url\n          product {\n            id\n            name\n            price\n            imageUrl\n            rating\n            countReview\n            url\n            priceStr\n            shop {\n              id\n              name\n              url\n              isOfficial\n              isPowerBadge\n              __typename\n            }\n            __typename\n          }\n          __typename\n        }\n        __typename\n      }\n      suggestion {\n        currentKeyword\n        suggestion\n        suggestionCount\n        instead\n        insteadCount\n        query\n        text\n        componentId\n        trackingOption\n        __typename\n      }\n      products {\n        id\n        name\n        ads {\n          id\n          productClickUrl\n          productWishlistUrl\n          shopClickUrl\n          productViewUrl\n          __typename\n        }\n        badges {\n          title\n          imageUrl\n          show\n          __typename\n        }\n        category: departmentId\n        categoryBreadcrumb\n        categoryId\n        categoryName\n        countReview\n        customVideoURL\n        discountPercentage\n        gaKey\n        imageUrl\n        labelGroups {\n          position\n          title\n          type\n          url\n          __typename\n        }\n        originalPrice\n        price\n        priceRange\n        rating\n        ratingAverage\n        shop {\n          shopId: id\n          name\n          url\n          city\n          isOfficial\n          isPowerBadge\n          __typename\n        }\n        url\n        isWishlist\n        stock\n        isAdult\n        freeOngkir {\n          isActive\n          imageUrl\n          __typename\n        }\n        ribbon {\n          text\n          color\n          __typename\n        }\n        __typename\n      }\n      violation {\n        headerText\n        descriptionText\n        imageURL\n        ctaURL\n        ctaApplink\n        buttonText\n        buttonType\n        __typename\n      }\n      __typename\n    }\n    __typename\n  }\n}\n"
    }]
    
    headers = {
        "Origin": "https://www.tokopedia.com",
        "Referer": f"https://www.tokopedia.com/search?st=product&q={keyword.replace(' ', '%20')}",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Content-Type": "application/json",
        "Accept": "*/*"
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code != 200:
            print(f"Gagal mengambil data. Status Code: {response.status_code}")
            return None
            
        data = response.json()
        
        # Mengekstrak list produk dari respons GraphQL
        products = data[0].get("data", {}).get("ace_search_product_v4", {}).get("data", {}).get("products", [])
        
        if not products:
            print("Tidak ada produk ditemukan atau diblokir oleh sistem.")
            return None
            
        results = []
        for item in products:
            shop_info = item.get("shop", {})
            product_name = item.get("name")
            
            # Harga dinormalisasi menghilangkan 'Rp' dan titik
            price_current = int(item.get("price", "Rp0").replace("Rp", "").replace(".", "").strip())
            
            # Tokopedia tidak memberikan `total_sold` langsung melainkan rating dan review count di Search API
            rating = float(item.get("ratingAverage", 0) if item.get("ratingAverage") != "" else 0)
            review_count = int(item.get("countReview", 0))
            
            shop_location = shop_info.get("city", "Unknown Region")
            official_store = "Yes" if shop_info.get("isOfficial", False) else "No"
            
            # Tokopedia terkadang memberi info diskon
            discount = item.get("discountPercentage", 0)
            
            # Normalisasi Kategori Dasar (seperti shopee)
            category = "General"
            if "mtb" in product_name.lower() or "gunung" in product_name.lower():
                category = "MTB"
            elif "road" in product_name.lower() or "balap" in product_name.lower():
                category = "Road Bike"
            elif "gravel" in product_name.lower():
                category = "Gravel"
                
            results.append({
                "Platform": "Tokopedia",
                "Product_Name": product_name,
                "Category": category,
                "Price_Current": price_current,
                "Discount_Percent": discount,
                "Total_Sold": "N/A", # Sering tertutup di search API (hanya bisa diambil per produk)
                "Region": shop_location,
                "Rating_Avg": rating,
                "Review_Count": review_count,
                "Official_Store_Status": official_store,
                "URL": item.get("url")
            })
            
        df = pd.DataFrame(results)
        print(f"Berhasil mengekstrak {len(df)} produk dari Tokopedia.")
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
        df_result = scrape_tokopedia(kw, limit=20)
        if df_result is not None:
            all_data.append(df_result)
        time.sleep(2) # Jeda agar tidak terkena rate limit/bot block
        
    if all_data:
        final_df = pd.concat(all_data, ignore_index=True)
        final_df.to_csv("tokopedia_market_data.csv", index=False)
        print("Data berhasil disimpan ke tokopedia_market_data.csv")
