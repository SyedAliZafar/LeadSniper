"""
api.py — Google Places API Integration for SMB Lead Finder
Handles geocoding, nearby search, place details, and pagination.
"""

import requests
import time
from typing import Callable, Optional

# ─────────────────────────────────────────────
#  BUSINESS CATEGORIES
#  Maps internal key → Google Places type + display info
# ─────────────────────────────────────────────
CATEGORIES = {
    "auto": {
        "label": "Auto / Automobile",
        "icon":  "🚗",
        "types": ["car_repair", "car_dealer", "car_wash", "car_rental"],
    },
    "restaurant": {
        "label": "Restaurant / Food",
        "icon":  "🍽️",
        "types": ["restaurant", "cafe", "bakery", "bar"],
    },
    "dental": {
        "label": "Dental / Healthcare",
        "icon":  "🦷",
        "types": ["dentist", "doctor", "physiotherapist", "pharmacy"],
    },
    "legal": {
        "label": "Legal / Law Firm",
        "icon":  "⚖️",
        "types": ["lawyer"],
    },
    "real_estate": {
        "label": "Real Estate",
        "icon":  "🏠",
        "types": ["real_estate_agency"],
    },
    "salon": {
        "label": "Hair / Beauty Salon",
        "icon":  "💇",
        "types": ["hair_care", "beauty_salon", "spa", "nail_salon"],
    },
    "gym": {
        "label": "Gym / Fitness",
        "icon":  "🏋️",
        "types": ["gym", "health"],
    },
    "plumbing": {
        "label": "Plumbing / Trades",
        "icon":  "🔧",
        "types": ["plumber", "electrician", "painter", "roofing_contractor"],
    },
    "accounting": {
        "label": "Accounting / Finance",
        "icon":  "📊",
        "types": ["accounting"],
    },
    "retail": {
        "label": "Retail / Shop",
        "icon":  "🛍️",
        "types": ["clothing_store", "shoe_store", "electronics_store",
                  "furniture_store", "hardware_store"],
    },
    "hotel": {
        "label": "Hotel / Hospitality",
        "icon":  "🏨",
        "types": ["lodging", "hotel"],
    },
    "cleaning": {
        "label": "Cleaning Services",
        "icon":  "🧹",
        "types": ["laundry"],
    },
    "education": {
        "label": "Education / Tutoring",
        "icon":  "📚",
        "types": ["school", "university", "library"],
    },
    "veterinary": {
        "label": "Veterinary / Pet Care",
        "icon":  "🐾",
        "types": ["veterinary_care", "pet_store"],
    },
}

BASE_URL = "https://maps.googleapis.com/maps/api"


class GooglePlacesAPI:
    """Wrapper around Google Places API for SMB discovery."""

    def __init__(self, api_key: str):
        self.key     = api_key
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "SMBLeadFinder/1.0"})

    # ── PUBLIC ────────────────────────────────

    def search_businesses(
        self,
        city: str,
        category: str,
        radius: int = 5000,
        stop_flag: Callable = lambda: False,
        progress_cb: Callable = lambda msg: None,
    ) -> list[dict]:
        """
        Main entry point.
        1. Geocode the city → lat/lng
        2. For each Google type in the category, run Nearby Search (with pagination)
        3. Fetch full details for each unique place
        4. Return deduplicated list of enriched business dicts
        """
        # Step 1: Geocode
        progress_cb(f"📍 Geocoding {city}…")
        lat, lng = self._geocode(city)

        cat_meta = CATEGORIES.get(category, CATEGORIES["auto"])
        all_places = {}   # place_id → basic info

        # Step 2: Nearby search for each type
        for place_type in cat_meta["types"]:
            if stop_flag():
                break
            progress_cb(f"🔎 Searching {cat_meta['label']} ({place_type}) in {city}…")
            places = self._nearby_search_all(lat, lng, place_type, radius, stop_flag, progress_cb)
            for p in places:
                all_places[p["place_id"]] = p

        total = len(all_places)
        progress_cb(f"📋 Found {total} unique places — fetching contact details…")

        # Step 3: Get details for each
        results = []
        for i, (place_id, basic) in enumerate(all_places.items(), 1):
            if stop_flag():
                break
            progress_cb(f"📞 Fetching details {i}/{total}: {basic.get('name','')[:40]}…")
            detail = self._get_place_details(place_id)
            if detail:
                results.append(detail)
            time.sleep(0.05)   # gentle rate limiting

        return results

    # ── GEOCODING ─────────────────────────────

    def _geocode(self, city: str) -> tuple[float, float]:
        r = self.session.get(
            f"{BASE_URL}/geocode/json",
            params={"address": city, "key": self.key},
            timeout=10,
        )
        data = r.json()
        if data.get("status") != "OK":
            raise RuntimeError(
                f"Geocoding failed for '{city}': {data.get('status')} — "
                f"{data.get('error_message','')}"
            )
        loc = data["results"][0]["geometry"]["location"]
        return loc["lat"], loc["lng"]

    # ── NEARBY SEARCH ─────────────────────────

    def _nearby_search_all(
        self,
        lat: float,
        lng: float,
        place_type: str,
        radius: int,
        stop_flag: Callable,
        progress_cb: Callable,
    ) -> list[dict]:
        """Fetch all pages (up to 60 results) for one type."""
        results = []
        params = {
            "location": f"{lat},{lng}",
            "radius":   radius,
            "type":     place_type,
            "key":      self.key,
        }
        url = f"{BASE_URL}/place/nearbysearch/json"

        while True:
            if stop_flag():
                break
            r    = self.session.get(url, params=params, timeout=10)
            data = r.json()

            status = data.get("status")
            if status not in ("OK", "ZERO_RESULTS"):
                # Don't crash on individual type errors
                break

            for place in data.get("results", []):
                results.append({
                    "place_id": place["place_id"],
                    "name":     place.get("name", ""),
                })

            next_token = data.get("next_page_token")
            if not next_token:
                break

            # Google requires a short delay before using next_page_token
            time.sleep(2)
            params = {"pagetoken": next_token, "key": self.key}

        return results

    # ── PLACE DETAILS ─────────────────────────

    def _get_place_details(self, place_id: str) -> Optional[dict]:
        """Fetch full contact details for one place."""
        fields = ",".join([
            "name",
            "formatted_address",
            "formatted_phone_number",
            "international_phone_number",
            "website",
            "rating",
            "user_ratings_total",
            "business_status",
            "opening_hours",
            "types",
            "url",
        ])
        r = self.session.get(
            f"{BASE_URL}/place/details/json",
            params={
                "place_id": place_id,
                "fields":   fields,
                "key":      self.key,
            },
            timeout=10,
        )
        data = r.json()
        if data.get("status") != "OK":
            return None

        result = data.get("result", {})

        # Skip permanently closed businesses
        if result.get("business_status") == "CLOSED_PERMANENTLY":
            return None

        website = result.get("website", "")
        # Trim to domain only for display clarity
        website_clean = _clean_website(website)

        # Try to infer email — not available via Places API, so we note this
        # Agencies typically follow up by visiting the website.
        # We provide the website so the user can extract the email manually
        # or using a subsequent scraping step.

        return {
            "place_id":  place_id,
            "name":      result.get("name", ""),
            "address":   result.get("formatted_address", ""),
            "phone":     result.get("formatted_phone_number")
                         or result.get("international_phone_number", ""),
            "email":     "",          # not provided by Places API — scrape website
            "website":   website_clean,
            "website_full": website,
            "rating":    result.get("rating", ""),
            "reviews":   result.get("user_ratings_total", ""),
            "maps_url":  result.get("url", ""),
            "types":     ", ".join(result.get("types", [])),
        }


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def _clean_website(url: str) -> str:
    """Return just the domain for display (e.g. example.com)."""
    if not url:
        return ""
    url = url.rstrip("/")
    for prefix in ("https://www.", "http://www.", "https://", "http://"):
        if url.startswith(prefix):
            url = url[len(prefix):]
            break
    # Remove trailing path for cleanliness in the table
    parts = url.split("/")
    return parts[0] if parts else url
