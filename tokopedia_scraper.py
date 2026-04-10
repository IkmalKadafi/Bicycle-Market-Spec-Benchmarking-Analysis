# -*- coding: utf-8 -*-
# Tokopedia Scraper - Bicycle Market Benchmarking
#
# Flow:
#   1. Buka halaman pencarian keyword
#   2. Ambil semua href dari elemen <a> produk via Selenium (bukan BeautifulSoup)
#      karena href di-generate JavaScript setelah render
#   3. Klik pagination/muat lebih banyak untuk lanjut ke halaman berikutnya
#   4. Buka setiap URL produk -> ekstrak data detail
#   5. Return DataFrame

import re
import time
import random
import pandas as pd
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException


# Konstanta
WAIT_TIMEOUT  = 15
SCROLL_PAUSE  = 1.5
MAX_PAGES     = 5
DETAIL_DELAY  = (2.0, 4.0)


# ══════════════════════════════════════════════════════════════════
# BAGIAN 1: Kumpulkan URL dari elemen Selenium (bukan HTML mentah)
# ══════════════════════════════════════════════════════════════════

def _scroll_page(driver, times=5, pause=SCROLL_PAUSE):
    """Scroll ke bawah untuk trigger lazy-load konten."""
    last_h = driver.execute_script("return document.body.scrollHeight")
    for _ in range(times):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(pause)
        new_h = driver.execute_script("return document.body.scrollHeight")
        if new_h == last_h:
            break
        last_h = new_h


def _extract_urls_via_selenium(driver):
    """
    Ambil href dari semua elemen <a> di halaman menggunakan Selenium.
    Ini penting karena href di Tokopedia di-generate JS dan
    tidak selalu tersedia di page_source mentah BeautifulSoup.
    Kita filter URL yang mengarah ke halaman produk.
    """
    urls = set()

    # Coba berbagai selector untuk kartu produk Tokopedia
    card_selectors = [
        "a[data-testid='lnkProductContainerProductCard']",
        "[data-testid='spnSRPProdCard'] a[href]",
        "[data-testid='divSRPContentProducts'] a[href]",
        "a[href*='/p/']",
    ]

    for selector in card_selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            for el in elements:
                try:
                    href = el.get_attribute("href")
                    if href and len(href) > 10:
                        clean = href.split("?")[0].split("#")[0]
                        # Filter: harus URL tokopedia.com yang mengandung nama toko (/nama-toko/)
                        if "tokopedia.com" in clean and clean.count("/") >= 4:
                            urls.add(clean)
                except StaleElementReferenceException:
                    continue
            if urls:
                break  # sudah dapat URL, berhenti coba selector lain
        except Exception:
            continue

    # Fallback: ambil semua <a href> yang mengandung tokopedia.com
    if not urls:
        try:
            elements = driver.find_elements(By.TAG_NAME, "a")
            for el in elements:
                try:
                    href = el.get_attribute("href") or ""
                    if "tokopedia.com" in href and "/p/" in href:
                        clean = href.split("?")[0]
                        urls.add(clean)
                except StaleElementReferenceException:
                    continue
        except Exception:
            pass

    return list(urls)


def _go_to_next_page(driver):
    """
    Coba navigasi ke halaman berikutnya.
    Tokopedia SRP menggunakan pagination bernomor — cari tombol angka/next.
    Return True jika berhasil, False jika tidak ada.
    """
    next_selectors_css = [
        "button[aria-label='Laman berikutnya']",
        "a[aria-label='Laman berikutnya']",
        "[data-testid='btnShopProductShowMore']",
        "nav[aria-label*='pagination'] button:last-child",
    ]
    next_selectors_xpath = [
        "//button[contains(., 'Muat Lebih Banyak')]",
        "//button[@data-testid='srpPaginationNext']",
        "//a[@aria-label='Laman berikutnya']",
        "//button[@aria-label='Laman berikutnya']",
        "//*[contains(@data-testid, 'btnLoadMore')]",
    ]

    for sel in next_selectors_css:
        try:
            btn = driver.find_element(By.CSS_SELECTOR, sel)
            if btn.is_displayed() and btn.is_enabled():
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
                time.sleep(0.8)
                btn.click()
                time.sleep(3.5)
                return True
        except Exception:
            continue

    for xpath in next_selectors_xpath:
        try:
            btn = driver.find_element(By.XPATH, xpath)
            if btn.is_displayed() and btn.is_enabled():
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
                time.sleep(0.8)
                btn.click()
                time.sleep(3.5)
                return True
        except Exception:
            continue

    return False


def collect_product_urls(driver, keyword, max_pages=MAX_PAGES, url_limit=60):
    """
    Buka halaman pencarian, scroll, ambil URL produk via Selenium,
    lalu navigasi ke halaman berikutnya hingga max_pages atau url_limit.
    """
    search_url = (
        f"https://www.tokopedia.com/search?st=product"
        f"&q={keyword.replace(' ', '%20')}"
    )

    print(f"  Membuka: {search_url}")
    driver.get(search_url)

    # Tunggu konten SRP muncul
    try:
        WebDriverWait(driver, WAIT_TIMEOUT).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR,
                 "[data-testid='divSRPContentProducts'],"
                 "[data-testid='spnSRPProdCard'],"
                 "a[href*='tokopedia']")
            )
        )
        print("  [OK] Halaman pencarian berhasil dimuat.")
    except TimeoutException:
        print(f"  [WARN] Timeout - lanjut dengan konten yang ada...")

    all_urls = set()

    for page_num in range(1, max_pages + 1):
        # Scroll dulu untuk lazy-load semua kartu produk
        print(f"  Scrolling halaman {page_num}...")
        _scroll_page(driver, times=6)

        # Ambil URL dari elemen Selenium (bukan BeautifulSoup)
        page_urls = _extract_urls_via_selenium(driver)
        new_urls = set(page_urls) - all_urls
        all_urls.update(new_urls)

        print(f"  Halaman {page_num}: +{len(new_urls)} URL baru (total: {len(all_urls)})")

        if len(all_urls) >= url_limit:
            print(f"  Limit {url_limit} produk tercapai.")
            break

        # Coba ke halaman berikutnya
        moved = _go_to_next_page(driver)
        if not moved:
            print(f"  Tidak ada halaman berikutnya, selesai di halaman {page_num}.")
            break

        # Scroll ke atas setelah pindah halaman agar konten baru ter-load
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(2)

    return list(all_urls)[:url_limit]


# ══════════════════════════════════════════════════════════════════
# BAGIAN 2: Ekstrak detail dari halaman produk
# ══════════════════════════════════════════════════════════════════

def _safe_text(soup, selectors):
    """Coba beberapa selector, kembalikan teks pertama yang ditemukan."""
    for sel in selectors:
        try:
            el = soup.select_one(sel)
            if el:
                txt = el.get_text(strip=True)
                if txt:
                    return txt
        except Exception:
            continue
    return None


def _parse_price(text):
    """Rp 1.250.000 -> 1250000"""
    if not text:
        return 0
    cleaned = re.sub(r"[^0-9]", "", str(text))
    return int(cleaned) if cleaned else 0


def _parse_sold_count(text):
    """
    Ubah teks jumlah terjual jadi format numerik murni.
    Contoh: '10 terjual' -> 10, '1,5 rb terjual' -> 1500, '10 rb+ terjual' -> 10000
    """
    if not text or text == "N/A":
        return 0
    t = text.lower().replace("+", "")
    m = re.search(r'(\d+(?:[.,]\d+)?)', t)
    if not m:
        return 0
    
    # Ekstrak angka (Ganti koma jadi titik untuk format float)
    num_str = m.group(1).replace(',', '.')
    try:
        val = float(num_str)
        if 'rb' in t or 'k' in t:
            val *= 1000
        elif 'jt' in t:
            val *= 1000000
        return int(val)
    except ValueError:
        return 0


def _get_category(name):
    """Tentukan kategori berdasarkan nama produk."""
    n = name.lower()
    if "listrik" in n or "elektrik" in n or "e-bike" in n or "ebike" in n or "e-mtb" in n:
        return "Listrik"
    if "mtb" in n or "gunung" in n or "mountain" in n or "trail" in n or "xc" in n:
        return "MTB/Gunung"
    if "road" in n or "balap" in n or "endurance" in n or "aero" in n:
        return "Roadbike/Balap"
    if "lipat" in n or "seli" in n or "folding" in n:
        return "Lipat/Folding"
    if "gravel" in n:
        return "Gravel"
    if "hybrid" in n or "commuter" in n or "city" in n:
        return "Hybrid/City"
    if "touring" in n:
        return "Touring"
    if "anak" in n or "kids" in n or "junior" in n:
        return "Sepeda Anak"
    if "wanita" in n or "ladies" in n or "women" in n:
        return "Sepeda Wanita"
    return "General"


# Daftar brand sepeda yang dikenal
_KNOWN_BRANDS = [
    # Brand Lokal Indonesia
    ("Polygon",      ["polygon"]),
    ("United",       ["united"]),
    ("Thrill",       ["thrill"]),
    ("Pacific",      ["pacific", "pasific"]),
    ("Genio",        ["genio"]),
    ("Element",      ["element"]),
    ("Exotic",       ["exotic"]),
    ("Wimcycle",     ["wimcycle"]),
    ("Wim Cycle",    ["wim cycle"]),
    ("Sepeda Lipat", ["seli"]),   # generic seli brand
    # Brand Internasional
    ("Trek",         ["trek"]),
    ("Giant",        ["giant"]),
    ("Specialized",  ["specialized"]),
    ("Scott",        ["scott"]),
    ("Merida",       ["merida"]),
    ("Cannondale",   ["cannondale"]),
    ("Cube",         ["cube"]),
    ("Brompton",     ["brompton"]),
    ("Dahon",        ["dahon"]),
    ("Tern",         ["tern"]),
    ("Fuji",         ["fuji"]),
    ("Marin",        ["marin"]),
    ("Kona",         ["kona"]),
    ("Transition",   ["transition"]),
    ("Rocky Mountain", ["rocky mountain"]),
    # Komponen
    ("Shimano",      ["shimano"]),
    ("SRAM",         ["sram"]),
    ("Campagnolo",   ["campagnolo"]),
    ("RockShox",     ["rockshox", "rock shox"]),
    ("Fox",          ["fox suspension", "fox racing"]),
]

def _get_brand(name):
    """Deteksi brand dari nama produk. Return nama brand atau 'Unknown'."""
    n = name.lower()
    for brand_name, keywords in _KNOWN_BRANDS:
        for kw in keywords:
            if kw in n:
                return brand_name
    return "Unknown"


# Kata kunci yang menandakan AKSESORIS (bukan sepeda utuh)
_ACCESSORY_KEYWORDS = [
    "helm", "helmet", "jersey", "sarung tangan", "gloves",
    "ban", "tyre", "tire", "inner tube", "ban dalam",
    "pedal", "sadel", "saddle", "handlebar", "setang",
    "rem", "brake", "kampas", "cable",
    "shifter", "derailleur", "cassette", "sprocket", "chainring",
    "chain", "rantai", "bottom bracket", "crankset", "crank",
    "hub", "velg", "rim", "spoke", "jari-jari",
    "fork", "garpu", "suspensi", "suspension",
    "seat post", "seatpost", "stem", "headset",
    "bottle", "botol", "cage", "lock", "kunci", "gembok",
    "pompa", "pump", "lampu", "light", "bel", "bell",
    "tas", "bag", "carrier", "rack", "keranjang",
    "spakbor", "fender", "mudguard",
    "grease", "pelumas", "oli", "lubricant",
    "toolkit", "tool", "alat",
    "stiker", "decal", "frame protector",
    "computer", "speedometer", "gps",
    "shoes", "sepatu", "cleats",
    "bib", "short", "celana",
    "kacamata", "glasses", "goggle",
    "handlebar tape", "grip",
    "water bottle", "hydration",
]

# Kata kunci yang memastikan ini SEPEDA
_BICYCLE_KEYWORDS = [
    "sepeda", "bicycle", "bike", "mtb", "roadbike", "road bike",
    "seli", "fixie", "bmx", "frameset", "frame set",
]

def _get_product_type(name):
    """
    Tentukan apakah produk adalah 'Sepeda' atau 'Aksesoris Sepeda'.
    Logika: cek keyword aksesoris dulu (lebih spesifik),
    lalu keyword sepeda. Default ke 'Sepeda' jika tidak jelas.
    """
    n = name.lower()
    for kw in _ACCESSORY_KEYWORDS:
        if kw in n:
            return "Aksesoris Sepeda"
    for kw in _BICYCLE_KEYWORDS:
        if kw in n:
            return "Sepeda"
    # Jika tidak ada keyword sepeda tapi ada kata terkait komponen
    return "Sepeda"  # default: asumsikan sepeda (karena scraping keyword sepeda)


def scrape_product_detail(driver, url):
    """
    Buka halaman produk dan ekstrak semua data yang dibutuhkan.
    Mengembalikan dict atau None jika gagal.
    """
    try:
        driver.get(url)

        # Tunggu nama produk muncul
        try:
            WebDriverWait(driver, WAIT_TIMEOUT).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR,
                     "[data-testid='lblPDPDetailProductName'], h1")
                )
            )
        except TimeoutException:
            pass

        # Scroll sedikit supaya lazy-load elemen muncul
        driver.execute_script("window.scrollBy(0, 500);")
        time.sleep(1.5)
        driver.execute_script("window.scrollBy(0, 500);")
        time.sleep(1)

        soup = BeautifulSoup(driver.page_source, "lxml")

        # Nama Produk
        name = _safe_text(soup, [
            "[data-testid='lblPDPDetailProductName']",
            "h1[class*='ProductTitle']",
            "h1",
        ])
        if not name:
            return None

        # Harga saat ini
        price_text = _safe_text(soup, [
            "[data-testid='lblPDPDetailProductPrice']",
            "[class*='price-value']",
        ])
        if not price_text:
            for el in soup.find_all(string=re.compile(r"Rp")):
                txt = str(el).strip()
                if "Rp" in txt and re.search(r"\d{4,}", txt):
                    price_text = txt
                    break

        price_current = _parse_price(price_text)

        # Harga asli (sebelum diskon)
        original_price_text = _safe_text(soup, [
            "[data-testid='lblPDPDetailOriginalPrice']",
            "del",
            "s",
        ])
        price_original = _parse_price(original_price_text)

        # Diskon %
        discount_text = _safe_text(soup, [
            "[data-testid='lblPDPDetailDiscountPercentage']",
            "[class*='discount']",
        ])
        discount_pct = 0
        if discount_text:
            m = re.search(r"(\d+)", discount_text)
            if m:
                discount_pct = int(m.group(1))

        # Rating
        rating_text = _safe_text(soup, [
            "[data-testid='lblPDPDetailProductRatingNumber']",
        ])
        rating = None
        if rating_text:
            m = re.search(r"(\d+(?:[.,]\d+)?)", rating_text)
            if m:
                try:
                    rating = float(m.group(1).replace(",", "."))
                except Exception:
                    pass

        # Jumlah ulasan
        review_text = _safe_text(soup, [
            "[data-testid='lblPDPDetailProductRatingCounter']",
        ])
        review_count = 0
        if review_text:
            m = re.search(r"(\d+)", review_text.replace(".", "").replace(",", ""))
            if m:
                review_count = int(m.group(1))

        # Jumlah terjual
        sold_text = _safe_text(soup, [
            "[data-testid='lblPDPDetailProductSoldCounter']",
        ])
        if not sold_text:
            for el in soup.find_all(string=re.compile(r"terjual", re.I)):
                txt = str(el).strip()
                if len(txt) < 40:
                    sold_text = txt
                    break

        # Nama Toko
        shop_name = _safe_text(soup, [
            "[data-testid='llbPDPFooterShopName']",
            "[class*='ShopName']",
        ])

        # Kota Toko (Lokasi_Toko)
        shop_city = "Unknown"
        # 1. Cari via data shop city di dalam cache script GraphQL (Akurat)
        match1 = re.search(r'"shop"\s*:\s*\{[^}]*"city"\s*:\s*"([^"]+)"', driver.page_source)
        if match1:
            shop_city = match1.group(1)
        else:
            match2 = re.search(r'"shopLocation"\s*:\s*"([^"]+)"', driver.page_source)
            if match2:
                shop_city = match2.group(1)
            else:
                # 2. Cari dari info pengiriman di halaman "Dikirim dari Kota/Kab"
                for p in soup.find_all(['p', 'span', 'b', 'div']):
                    text = p.get_text(strip=True)
                    if 'Dikirim dari' in text:
                        b_tag = p.find_next('b') or p.find('b')
                        if b_tag:
                            shop_city = b_tag.get_text(strip=True)
                            break
                        clean = text.replace('Dikirim dari', '').strip()
                        if len(clean) < 30 and len(clean) > 3:
                            shop_city = clean
                            break

        # Official Store
        is_official = "No"
        if soup.select_one("[data-testid='lblPDPFooterOfficialStoreBadge']"):
            is_official = "Yes"
        elif soup.find(string=re.compile(r"Official Store", re.I)):
            is_official = "Yes"

        # Kondisi
        condition = _safe_text(soup, [
            "[data-testid='lblPDPDetailCondition']",
        ]) or "Baru"

        # Stok
        stock_text = _safe_text(soup, [
            "[data-testid='lblPDPDetailProductStock']",
        ])

        return {
            "Platform": "Tokopedia",
            "Product_Name": name[:120],
            "Brand": _get_brand(name),
            "Product_Type": _get_product_type(name),
            "Category": _get_category(name),
            "Price_Current": price_current,
            "Price_Original": price_original if price_original > 0 else price_current,
            "Discount_Pct": discount_pct,
            "Total_Sold": sold_text or "N/A",
            "Total_Sold_Numeric": _parse_sold_count(sold_text),
            "Stock_Info": stock_text or "N/A",
            "Condition": condition,
            "Rating_Avg": rating,
            "Review_Count": review_count,
            "Shop_Name": shop_name or "N/A",
            "Lokasi_Toko": shop_city or "N/A",
            "Official_Store_Status": is_official,
            "URL": url,
        }

    except Exception as e:
        print(f"    [ERROR] {url}: {e}")
        return None


# ══════════════════════════════════════════════════════════════════
# BAGIAN 3: Fungsi utama
# ══════════════════════════════════════════════════════════════════

def scrape_tokopedia(driver, keyword, limit=60):
    """
    Scrape Tokopedia:
      1. Kumpulkan URL produk dari halaman pencarian via Selenium
      2. Navigasi halaman berikutnya (pagination)
      3. Buka tiap URL produk -> ekstrak data detail
      4. Return DataFrame
    """
    print(f"\nScraping Tokopedia: '{keyword}'")
    print("-" * 60)

    # Step 1: Kumpulkan URL produk
    print("[Step 1] Mengumpulkan URL produk via Selenium...")
    product_urls = collect_product_urls(driver, keyword,
                                        max_pages=MAX_PAGES,
                                        url_limit=limit)

    if not product_urls:
        print("  Tidak ada URL produk yang ditemukan.")
        return pd.DataFrame()

    print(f"\n  Total URL dikumpulkan: {len(product_urls)}")

    # Step 2: Buka tiap halaman produk
    print(f"\n[Step 2] Memproses {len(product_urls)} halaman produk...")
    results = []

    for idx, url in enumerate(product_urls, 1):
        print(f"  [{idx}/{len(product_urls)}] {url[:80]}")

        row = scrape_product_detail(driver, url)
        if row:
            results.append(row)
            price_fmt = f"Rp {row['Price_Current']:,}" if row['Price_Current'] else "N/A"
            print(f"    [OK] {row['Product_Name'][:55]} | {price_fmt}")
        else:
            print(f"    [SKIP] Gagal ekstrak data")

        # Jeda random antar produk
        time.sleep(random.uniform(*DETAIL_DELAY))

    df = pd.DataFrame(results)
    print(f"\n[DONE] {len(df)} produk berhasil diambil untuk '{keyword}'.")
    return df
