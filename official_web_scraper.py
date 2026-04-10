import requests
from bs4 import BeautifulSoup
import pandas as pd
import re

def scrape_official_web(url, brand="Unknown"):
    """
    Fungsi template untuk melakukan scraping dari website resmi (Ground Truth).
    Misal mengambil data MSRP dan deskripsi spesifikasi mentah.
    """
    print(f"Mengambil data dari website resmi: {url}")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            print("Gagal mengambil halaman.")
            return None
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # PENTING: Class-class CSS ini disesuaikan dengan struktur HTML masing-masing web official
        # Di bawah ini adalah contoh/mockup CSS selector
        product_name_element = soup.find("h1", class_="product-title")
        price_element = soup.find("span", class_="product-price")
        description_element = soup.find("div", class_="product-description")
        
        product_name = product_name_element.text.strip() if product_name_element else "Unknown Bike"
        price_msrp_text = price_element.text.strip() if price_element else "0"
        
        # Ekstraksi Harga (Cleaning text to integer)
        price_msrp = re.sub(r"[^\d]", "", price_msrp_text)
        price_msrp = int(price_msrp) if price_msrp else 0
        
        # Ambil raw deskripsi untuk spesifikasi
        raw_description = description_element.text.strip() if description_element else ""
        
        # Ekstraksi Spesifikasi menggunakan REGEX (Sesuai Konsep Data Parsing)
        # Ekstraksi Speed (Contoh: "11 speed", "12 Speed")
        speed_match = re.search(r"(\d+)\s?-?[sS]peed", raw_description)
        drivetrain_speed = speed_match.group(1) if speed_match else "Unknown"
        
        # Ekstraksi Groupset Brand
        groupset_brand = "Unknown"
        if re.search(r"shimano", raw_description, re.IGNORECASE):
            groupset_brand = "Shimano"
        elif re.search(r"sram", raw_description, re.IGNORECASE):
            groupset_brand = "SRAM"
        elif re.search(r"sensah", raw_description, re.IGNORECASE):
            groupset_brand = "Sensah"
            
        # Ekstraksi Frame Material
        frame_material = "Alloy" # Default
        if re.search(r"carbon", raw_description, re.IGNORECASE):
            frame_material = "Carbon"
        elif re.search(r"steel|baja|cromoly", raw_description, re.IGNORECASE):
            frame_material = "Steel"
        
        result = {
            "Brand": brand,
            "Product_Name": product_name,
            "Price_MSRP": price_msrp,
            "Frame_Material": frame_material,
            "Groupset_Brand": groupset_brand,
            "Drivetrain_Speed": drivetrain_speed,
            "Raw_Description": raw_description[:200] + "..." # Truncate for display
        }
        
        df = pd.DataFrame([result])
        return df

    except Exception as e:
        print(f"Error scraping official web: {e}")
        return None

if __name__ == "__main__":
    # Contoh penggunaan URL fiktif untuk demo. Anda harus mengganti dengan URL asli.
    demo_url = "https://example-bicycle-brand.com/products/mtb-pro-carbon-12s"
    
    # Dalam implementasi sesungguhnya, kumpulkan list URL lalu loop di sini
    df_official = scrape_official_web(demo_url, brand="ExampleBikes")
    if df_official is not None:
        print(df_official)
        df_official.to_csv("official_web_ground_truth.csv", index=False)
        print("Data berhasil disimpan ke official_web_ground_truth.csv")
