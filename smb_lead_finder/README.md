# 🔍 SMB Lead Finder — Agency Edition
**Local business discovery tool powered by Google Places API**  
Built for SEO & web agencies to find and export small business leads.

---

## 📋 Features

- **Browse by city + category** — Search any city worldwide across 14 business categories
- **Live Google Places data** — Real business names, addresses, phone numbers, websites
- **🔥 Hot lead detection** — Businesses with no website highlighted in red (prime SEO targets)
- **Pipeline system** — Cherry-pick leads and manage them in a separate pipeline tab
- **CSV export** — Export all leads or hot-leads-only to a clean spreadsheet
- **Detail popups** — Double-click any row for full business info + Google Maps link
- **Pagination** — Fetches up to 60 results per category type (3 pages × 20)

---

## ⚡ Quick Start

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Get a Google Places API Key (free tier available)
1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project (or use an existing one)
3. Go to **APIs & Services → Library**
4. Enable these two APIs:
   - **Places API**
   - **Geocoding API**
5. Go to **APIs & Services → Credentials → Create Credentials → API Key**
6. Copy your key

> **Free tier:** Google gives $200/month of free usage (~5,000–20,000 searches depending on endpoint). For typical agency use, this is more than enough.

### 3. Run the app
```bash
python app.py
```

### 4. Use the app
1. Paste your API key in the top-right header field
2. Select a city (preset dropdown or type a custom city)
3. Select a business category
4. Set your search radius (5km is a good default)
5. Click **Find Local Businesses**
6. Results load with contact info — red rows = no website = best leads
7. Tick checkboxes (or use "Select No-Website Only"), then click **Add to Pipeline**
8. Export to CSV anytime

---

## 📁 File Structure

```
smb_lead_finder/
├── app.py              ← Main GUI application (Tkinter)
├── api.py              ← Google Places API integration
├── requirements.txt    ← Python dependencies (just `requests`)
└── README.md           ← This file
```

---

## 🗂 Categories Available

| Category | Google Places Types |
|---|---|
| 🚗 Auto / Automobile | car_repair, car_dealer, car_wash, car_rental |
| 🍽️ Restaurant / Food | restaurant, cafe, bakery, bar |
| 🦷 Dental / Healthcare | dentist, doctor, physiotherapist, pharmacy |
| ⚖️ Legal / Law Firm | lawyer |
| 🏠 Real Estate | real_estate_agency |
| 💇 Hair / Beauty | hair_care, beauty_salon, spa, nail_salon |
| 🏋️ Gym / Fitness | gym, health |
| 🔧 Plumbing / Trades | plumber, electrician, painter, roofing_contractor |
| 📊 Accounting | accounting |
| 🛍️ Retail / Shop | clothing_store, shoe_store, electronics_store, ... |
| 🏨 Hotel / Hospitality | lodging, hotel |
| 🧹 Cleaning | laundry |
| 📚 Education | school, university, library |
| 🐾 Veterinary / Pet | veterinary_care, pet_store |

---

## 📊 CSV Export Columns

| Column | Description |
|---|---|
| name | Business name |
| city | City searched |
| category | Category label |
| address | Full formatted address |
| phone | Local phone number |
| email | Email (blank — see note below) |
| website | Website domain |
| rating | Google star rating |
| reviews | Number of reviews |
| place_id | Google Place ID (unique identifier) |
| found_at | Timestamp when you added to pipeline |

> **Note on emails:** Google Places API does not provide email addresses. To get emails, visit the business website after export. A future enhancement could add a scraping step to extract `mailto:` links from each website automatically.

---

## 💡 Tips for Agency Outreach

1. **Filter by "No Website"** — Use the red-highlighted rows or the "Select No-Website Only" button. These are businesses actively losing revenue from no web presence — easiest pitch.

2. **Low review count** — Businesses with <20 reviews often haven't invested in digital yet. Great SEO upsell.

3. **Export city-by-city** — Run the same category across multiple cities and combine CSVs for a big outreach list.

4. **Google Maps link** — Double-click any row and use "Open in Google Maps" to verify the business before cold outreach.

5. **Personalise your pitch** — The address tells you the neighbourhood. The review count tells you how established they are. Use this context.

---

## 🔧 Extending the App

**Add email scraping:**  
After export, use `requests` + `BeautifulSoup` to scrape each website for `mailto:` links:
```python
from bs4 import BeautifulSoup
import re

def scrape_email(url):
    try:
        r = requests.get(url, timeout=5)
        emails = re.findall(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}', r.text)
        return emails[0] if emails else ""
    except:
        return ""
```

**Add bulk city crawling:**  
Loop `search_businesses()` over a list of cities and append results to one CSV.

---

## 📝 License
Free for personal and agency use.
