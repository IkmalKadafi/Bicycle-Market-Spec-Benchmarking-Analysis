# Keterangan Dataset: Master Bicycle Market Data Cleaned

## 1. Deskripsi Data
Dataset `Master_Bicycle_Market_Data_Cleaned.csv` adalah hasil ekstraksi dan agregasi data pasar sepeda beserta aksesorisnya. Dataset ini memuat informasi terperinci mengenai spesifikasi produk, matriks harga (harga asli, diskon, dan harga saat ini), performa penjualan (jumlah terjual, rating, ulasan), serta informasi profil toko. Dataset ini sangat berguna untuk keperluan analisis pasar (*market intelligence*), *benchmarking* harga, pemetaan sebaran produk, dan pengolahan data intelijen harga kompetitif di bidang industri sepeda.

## 2. Sumber dan Teknik Pengambilan Data
*   **Sumber Data**: Platform _E-commerce_ Tokopedia.
*   **Teknik Pengambilan Data**: Data dihimpun melalui metode *Web Scraping* otomatis berbasis peramban (*browser-based scraper*) menggunakan *script* Python. Proses berfokus pada ekstraksi data terstruktur langsung dari elemen antar-muka halaman produk atau hasil pencarian di situs Tokopedia. Setelah proses *scraping*, data mentah dimasukkan ke dalam tahapan pembersihan (*data cleaning*). Tahapan ini (diduga dilakukan oleh *script* seperti `process_data.py`) menertibkan data harga, mengekstrak angka metrik penjualan yang sebelumnya berupa teks ("Terjual 80+"), serta mengkategorikan dan memastikan *brand* maupun produk relevan secara rapi ke dalam bentuk *dataset* tabular CSV.  

## 3. Keterangan Kolom dan Tipe Data

Berikut adalah detail kamus data (*data dictionary*) untuk setiap kolom di dalam dataset:

| Nama Kolom | Tipe Data | Deskripsi |
| :--- | :--- | :--- |
| `Platform` | Teks (String) | Nama platform _e-commerce_ tempat data diambil (contoh: Tokopedia). |
| `Product_Name` | Teks (String) | Nama lengkap produk sebagaimana tertera pada halaman produk situs. |
| `Brand` | Teks (String) | Merek produk (contoh: Polygon, United, Shimano). Jika tidak dapat dideteksi, bernilai 'Unknown'. |
| `Product_Type` | Teks (String) | Klasifikasi tipe produk utama (contoh: 'Sepeda' atau 'Aksesoris Sepeda'). |
| `Category` | Teks (String) | Kategori spesifik dari produk jenis sepeda (contoh: MTB/Gunung, Gravel, Lipat/Folding, Roadbike/Balap). |
| `Price_Current` | Angka Bulat (Integer) | Harga jual saat ini (harga akhir setelah didiskon) dalam Rupiah. |
| `Price_Original` | Angka Bulat (Integer) | Harga asli atau harga ritel sebelum diberikan diskon dalam Rupiah. |
| `Discount_Pct` | Angka Bulat (Integer) | Persentase diskon yang diberikan pada produk tersebut. Bernilai 0 jika tidak diskon. |
| `Total_Sold` | Teks (String) | Teks keterangan angka barang terjual (contoh: 'Terjual80+', '1 barang berhasil terjual'). |
| `Total_Sold_Numeric` | Angka Bulat (Integer) | Ekstraksi angka murni dari jumlah produk yang terjual untuk kemudahan kalkulasi statistik. |
| `Stock_Info` | Teks (String) | Informasi status ketersediaan stok fisik barang. |
| `Condition` | Teks (String) | Status kondisi produk yang dijual (contoh: Baru atau Bekas). |
| `Rating_Avg` | Angka Desimal (Float) | Rata-rata penilaian/bintang yang diberikan pembeli (dari skala tertinggi 5.0). |
| `Review_Count` | Angka Bulat (Integer) | Akumulasi jumlah ulasan (review) yang masuk untuk produk tersebut. |
| `Shop_Name` | Teks (String) | Nama toko (*merchant*) yang menjual produk tersebut di platform _e-commerce_. |
| `Lokasi_Toko` | Teks (String) | Representasi lokasi kota/kabupaten tempat toko/penjual berada pengiriman barang. |
| `Official_Store_Status`| Teks (String) | Status keanggotaan/verifikasi toko, apakah merupakan Official Store atau bukan (Yes/No). |
| `URL` | Teks (String) | Tautan web aktual (*hyperlink*) yang mengarah langsung ke halaman asli produk tujuan. |
