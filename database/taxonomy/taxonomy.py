"""
Standard Commerce360 taxonomy:
- 4 Industries
- 31 Standard Categories + Subcategories
- Source label -> Standard Category mapping rules
- 28 States + 8 Union Territories of India + major city coordinates
"""
from __future__ import annotations

from typing import Dict, List, Tuple

# Industry -> Category -> [Subcategories]
TAXONOMY: Dict[str, Dict[str, List[str]]] = {
    "Food Delivery": {
        "Fast Food": ["Burgers", "Pizza", "Sandwiches & Wraps", "Fried Chicken", "Rolls"],
        "Regular Meals": ["North Indian Meals", "South Indian Meals", "Biryani & Bowls", "Combos"],
        "Thali": ["Veg Thali", "Non-Veg Thali", "Deluxe & Mini Thali"],
        "Chinese Food": ["Noodles & Fried Rice", "Manchurian & Starters", "Momos & Dimsum"],
        "Healthy Food": ["Salads & Bowls", "High-Protein Meals", "Keto & Low-Calorie"],
        "Snacks": ["Chaat & Street Food", "Samosa & Pakora", "Savory Bites"],
        "Desserts": ["Ice Cream", "Cakes & Pastries", "Indian Mithai"],
        "Beverages": ["Coffee & Tea", "Shakes & Smoothies", "Juices & Coolers"],
    },
    "Quick Commerce": {
        "Grocery": ["Staples & Atta", "Rice & Pulses", "Cooking Oils & Ghee", "Spices & Masala"],
        "Fruits & Vegetables": ["Fresh Vegetables", "Fresh Fruits", "Exotics & Herbs"],
        "Dairy": ["Milk", "Curd & Paneer", "Butter, Cheese & Eggs", "Bread & Bakery"],
        "Snacks": ["Chips & Namkeen", "Biscuits & Cookies", "Chocolates & Confectionery"],
        "Beverages": ["Soft Drinks & Sodas", "Tea & Coffee", "Energy & Health Drinks"],
        "Personal Care": ["Bath & Body", "Hair Care", "Oral Care", "Grooming"],
        "Household": ["Detergents & Cleaners", "Paper & Disposables", "Kitchen Supplies"],
        "Baby Care": ["Diapers & Wipes", "Baby Food", "Baby Skin Care"],
    },
    "E-Commerce": {
        "Fashion": ["Men's Apparel", "Women's Apparel", "Ethnic Wear", "Kids' Fashion"],
        "Beauty & Makeup": ["Lip & Eye Makeup", "Face Makeup", "Fragrances"],
        "Skincare": ["Cleansers & Serums", "Moisturizers & Sunscreens", "Masks & Toners"],
        "Electronics": ["Smartphones & Accessories", "Laptops & Audio", "Home Appliances"],
        "Home & Kitchen": ["Cookware & Dining", "Home Decor", "Storage & Organization"],
        "Footwear": ["Casual & Sneakers", "Sports Shoes", "Ethnic & Formal Footwear"],
        "Sports & Fitness": ["Gym Equipment", "Yoga & Activewear", "Outdoor Sports"],
        "Books & Stationery": ["Fiction & Non-Fiction", "Academic & Exam Prep", "Office Stationery"],
    },
    "Mobility": {
        "Bike Rides": ["Solo Bike Taxi", "Parcel Bike"],
        "Auto Rides": ["Metered / App Auto", "Auto Priority"],
        "Economy Cabs": ["Mini Hatchback", "Sedan Prime"],
        "Premium Cabs": ["Executive Sedan", "SUV / XL"],
        "Shared Rides": ["Commute Pool", "Shuttle"],
        "Outstation": ["One-Way Intercity", "Round-Trip Intercity"],
        "Rentals": ["Hourly 2-4 Hr", "Full-Day 8-12 Hr"],
    },
}

# (industry, source_system, source_label, standard_category, standard_subcategory)
CATEGORY_MAPPINGS: List[Tuple[str, str, str, str, str | None]] = [
    # Food Delivery (Zomato / Swiggy cuisine strings)
    ("Food Delivery", "zomato", "North Indian", "Regular Meals", "North Indian Meals"),
    ("Food Delivery", "zomato", "South Indian", "Regular Meals", "South Indian Meals"),
    ("Food Delivery", "zomato", "Biryani", "Regular Meals", "Biryani & Bowls"),
    ("Food Delivery", "zomato", "Pizza", "Fast Food", "Pizza"),
    ("Food Delivery", "zomato", "Burger", "Fast Food", "Burgers"),
    ("Food Delivery", "zomato", "Fast Food", "Fast Food", "Sandwiches & Wraps"),
    ("Food Delivery", "zomato", "Chinese", "Chinese Food", "Noodles & Fried Rice"),
    ("Food Delivery", "zomato", "Momos", "Chinese Food", "Momos & Dimsum"),
    ("Food Delivery", "zomato", "Healthy Food", "Healthy Food", "Salads & Bowls"),
    ("Food Delivery", "zomato", "Street Food", "Snacks", "Chaat & Street Food"),
    ("Food Delivery", "zomato", "Desserts", "Desserts", "Cakes & Pastries"),
    ("Food Delivery", "zomato", "Ice Cream", "Desserts", "Ice Cream"),
    ("Food Delivery", "zomato", "Beverages", "Beverages", "Coffee & Tea"),
    ("Food Delivery", "swiggy", "Thalis", "Thali", "Veg Thali"),
    ("Food Delivery", "swiggy", "North Indian", "Regular Meals", "North Indian Meals"),
    ("Food Delivery", "swiggy", "South Indian", "Regular Meals", "South Indian Meals"),
    ("Food Delivery", "swiggy", "Pizzas", "Fast Food", "Pizza"),
    ("Food Delivery", "swiggy", "Burgers", "Fast Food", "Burgers"),
    ("Food Delivery", "swiggy", "Chinese", "Chinese Food", "Noodles & Fried Rice"),
    ("Food Delivery", "swiggy", "Snacks", "Snacks", "Chaat & Street Food"),
    ("Food Delivery", "swiggy", "Sweets", "Desserts", "Indian Mithai"),
    ("Food Delivery", "swiggy", "Beverages", "Beverages", "Shakes & Smoothies"),
    ("Food Delivery", "swiggy", "Healthy Food", "Healthy Food", "Salads & Bowls"),
    # Quick Commerce (BigBasket / Instacart source categories)
    ("Quick Commerce", "bigbasket", "Foodgrains, Oil & Masala", "Grocery", "Staples & Atta"),
    ("Quick Commerce", "bigbasket", "Fruits & Vegetables", "Fruits & Vegetables", "Fresh Vegetables"),
    ("Quick Commerce", "bigbasket", "Bakery, Cakes & Dairy", "Dairy", "Milk"),
    ("Quick Commerce", "bigbasket", "Eggs, Meat & Fish", "Dairy", "Butter, Cheese & Eggs"),
    ("Quick Commerce", "bigbasket", "Snacks & Branded Foods", "Snacks", "Chips & Namkeen"),
    ("Quick Commerce", "bigbasket", "Beverages", "Beverages", "Tea & Coffee"),
    ("Quick Commerce", "bigbasket", "Beauty & Hygiene", "Personal Care", "Bath & Body"),
    ("Quick Commerce", "bigbasket", "Cleaning & Household", "Household", "Detergents & Cleaners"),
    ("Quick Commerce", "bigbasket", "Baby Care", "Baby Care", "Diapers & Wipes"),
    ("Quick Commerce", "instacart", "produce", "Fruits & Vegetables", "Fresh Fruits"),
    ("Quick Commerce", "instacart", "dairy eggs", "Dairy", "Milk"),
    ("Quick Commerce", "instacart", "snacks", "Snacks", "Chips & Namkeen"),
    ("Quick Commerce", "instacart", "beverages", "Beverages", "Soft Drinks & Sodas"),
    ("Quick Commerce", "instacart", "household", "Household", "Paper & Disposables"),
    ("Quick Commerce", "instacart", "personal care", "Personal Care", "Oral Care"),
    ("Quick Commerce", "instacart", "babies", "Baby Care", "Baby Food"),
    ("Quick Commerce", "instacart", "pantry", "Grocery", "Cooking Oils & Ghee"),
    # E-Commerce (Amazon / Flipkart / Olist source categories)
    ("E-Commerce", "amazon_india", "Electronics", "Electronics", "Smartphones & Accessories"),
    ("E-Commerce", "amazon_india", "Computers&Accessories", "Electronics", "Laptops & Audio"),
    ("E-Commerce", "amazon_india", "Home&Kitchen", "Home & Kitchen", "Cookware & Dining"),
    ("E-Commerce", "amazon_india", "OfficeProducts", "Books & Stationery", "Office Stationery"),
    ("E-Commerce", "flipkart", "Clothing", "Fashion", "Men's Apparel"),
    ("E-Commerce", "flipkart", "Footwear", "Footwear", "Casual & Sneakers"),
    ("E-Commerce", "flipkart", "Beauty and Personal Care", "Skincare", "Cleansers & Serums"),
    ("E-Commerce", "flipkart", "Makeup", "Beauty & Makeup", "Face Makeup"),
    ("E-Commerce", "flipkart", "Sports & Fitness", "Sports & Fitness", "Gym Equipment"),
    ("E-Commerce", "flipkart", "Mobiles & Accessories", "Electronics", "Smartphones & Accessories"),
    ("E-Commerce", "flipkart", "Home Furnishing", "Home & Kitchen", "Home Decor"),
    ("E-Commerce", "flipkart", "Books", "Books & Stationery", "Fiction & Non-Fiction"),
    # Mobility (Uber Ride Analytics / Ola / Rapido)
    ("Mobility", "uber_analytics", "Bike", "Bike Rides", "Solo Bike Taxi"),
    ("Mobility", "uber_analytics", "eBike", "Bike Rides", "Solo Bike Taxi"),
    ("Mobility", "uber_analytics", "Auto", "Auto Rides", "Metered / App Auto"),
    ("Mobility", "uber_analytics", "Go Mini", "Economy Cabs", "Mini Hatchback"),
    ("Mobility", "uber_analytics", "Go Sedan", "Economy Cabs", "Sedan Prime"),
    ("Mobility", "uber_analytics", "Premier Sedan", "Premium Cabs", "Executive Sedan"),
    ("Mobility", "uber_analytics", "UberXL", "Premium Cabs", "SUV / XL"),
    ("Mobility", "uber_analytics", "Pool", "Shared Rides", "Commute Pool"),
    ("Mobility", "uber_analytics", "Intercity", "Outstation", "One-Way Intercity"),
    ("Mobility", "uber_analytics", "Rentals", "Rentals", "Hourly 2-4 Hr"),
]

# All 28 States + 8 Union Territories of India (Section 6)
# Format: (state_name, state_code, location_type, region, capital_or_major_city, lat, lon, city_tier)
INDIA_STATES_AND_UTS: List[Tuple[str, str, str, str, str, float, float, str]] = [
    # 28 States
    ("Andhra Pradesh", "AP", "State", "South", "Visakhapatnam", 17.6868, 83.2185, "Tier 2"),
    ("Arunachal Pradesh", "AR", "State", "Northeast", "Itanagar", 27.0844, 93.6053, "Tier 3"),
    ("Assam", "AS", "State", "Northeast", "Guwahati", 26.1445, 91.7362, "Tier 2"),
    ("Bihar", "BR", "State", "East", "Patna", 25.5941, 85.1376, "Tier 2"),
    ("Chhattisgarh", "CG", "State", "Central", "Raipur", 21.2514, 81.6296, "Tier 2"),
    ("Goa", "GA", "State", "West", "Panaji", 15.4909, 73.8278, "Tier 2"),
    ("Gujarat", "GJ", "State", "West", "Ahmedabad", 23.0225, 72.5714, "Tier 1"),
    ("Haryana", "HR", "State", "North", "Gurugram", 28.4595, 77.0266, "Tier 1"),
    ("Himachal Pradesh", "HP", "State", "North", "Shimla", 31.1048, 77.1734, "Tier 3"),
    ("Jharkhand", "JH", "State", "East", "Ranchi", 23.3441, 85.3096, "Tier 2"),
    ("Karnataka", "KA", "State", "South", "Bengaluru", 12.9716, 77.5946, "Tier 1"),
    ("Kerala", "KL", "State", "South", "Kochi", 9.9312, 76.2673, "Tier 2"),
    ("Madhya Pradesh", "MP", "State", "Central", "Indore", 22.7196, 75.8577, "Tier 2"),
    ("Maharashtra", "MH", "State", "West", "Mumbai", 19.0760, 72.8777, "Tier 1"),
    ("Manipur", "MN", "State", "Northeast", "Imphal", 24.8170, 93.9368, "Tier 3"),
    ("Meghalaya", "ML", "State", "Northeast", "Shillong", 25.5788, 91.8933, "Tier 3"),
    ("Mizoram", "MZ", "State", "Northeast", "Aizawl", 23.7271, 92.7176, "Tier 3"),
    ("Nagaland", "NL", "State", "Northeast", "Kohima", 25.6751, 94.1086, "Tier 3"),
    ("Odisha", "OR", "State", "East", "Bhubaneswar", 20.2961, 85.8245, "Tier 2"),
    ("Punjab", "PB", "State", "North", "Ludhiana", 30.9010, 75.8573, "Tier 2"),
    ("Rajasthan", "RJ", "State", "North", "Jaipur", 26.9124, 75.7873, "Tier 2"),
    ("Sikkim", "SK", "State", "Northeast", "Gangtok", 27.3389, 88.6065, "Tier 3"),
    ("Tamil Nadu", "TN", "State", "South", "Chennai", 13.0827, 80.2707, "Tier 1"),
    ("Telangana", "TG", "State", "South", "Hyderabad", 17.3850, 78.4867, "Tier 1"),
    ("Tripura", "TR", "State", "Northeast", "Agartala", 23.8315, 91.2868, "Tier 3"),
    ("Uttar Pradesh", "UP", "State", "North", "Lucknow", 26.8467, 80.9462, "Tier 2"),
    ("Uttarakhand", "UK", "State", "North", "Dehradun", 30.3165, 78.0322, "Tier 2"),
    ("West Bengal", "WB", "State", "East", "Kolkata", 22.5726, 88.3639, "Tier 1"),
    # 8 Union Territories
    ("Andaman and Nicobar Islands", "AN", "Union Territory", "South", "Port Blair", 11.6234, 92.7265, "Tier 3"),
    ("Chandigarh", "CH", "Union Territory", "North", "Chandigarh", 30.7333, 76.7794, "Tier 2"),
    ("Dadra and Nagar Haveli and Daman and Diu", "DN", "Union Territory", "West", "Daman", 20.3974, 72.8328, "Tier 3"),
    ("Delhi", "DL", "Union Territory", "North", "New Delhi", 28.6139, 77.2090, "Tier 1"),
    ("Jammu and Kashmir", "JK", "Union Territory", "North", "Srinagar", 34.0837, 74.7973, "Tier 2"),
    ("Ladakh", "LA", "Union Territory", "North", "Leh", 34.1526, 77.5771, "Tier 3"),
    ("Lakshadweep", "LD", "Union Territory", "South", "Kavaratti", 10.5593, 72.6358, "Tier 3"),
    ("Puducherry", "PY", "Union Territory", "South", "Puducherry", 11.9416, 79.8083, "Tier 2"),
]

# Additional major commercial cities for deeper drill-down
EXTRA_MAJOR_CITIES: List[Tuple[str, str, str, str, str, float, float, str]] = [
    ("Maharashtra", "MH", "State", "West", "Pune", 18.5204, 73.8567, "Tier 1"),
    ("Maharashtra", "MH", "State", "West", "Nagpur", 21.1458, 79.0882, "Tier 2"),
    ("Gujarat", "GJ", "State", "West", "Surat", 21.1702, 72.8311, "Tier 2"),
    ("Uttar Pradesh", "UP", "State", "North", "Noida", 28.5355, 77.3910, "Tier 1"),
    ("Uttar Pradesh", "UP", "State", "North", "Kanpur", 26.4499, 80.3319, "Tier 2"),
    ("Karnataka", "KA", "State", "South", "Mysuru", 12.2958, 76.6394, "Tier 2"),
    ("Tamil Nadu", "TN", "State", "South", "Coimbatore", 11.0168, 76.9558, "Tier 2"),
]


def slugify(text: str) -> str:
    return (
        text.lower()
        .replace("&", "and")
        .replace("'", "")
        .replace(" ", "-")
        .replace("--", "-")
        .strip("-")
    )


def resolve_category(
    industry: str,
    raw_label: str | None,
    source_system: str | None = None,
) -> str:
    """Resolve a raw source category/cuisine label to a standard Commerce360 category."""
    valid_cats = list(TAXONOMY.get(industry, {}).keys())
    if not valid_cats:
        return "Regular Meals"
    if not raw_label:
        return valid_cats[0]

    cleaned = raw_label.strip().lower()

    # Exact lookup in CATEGORY_MAPPINGS
    for ind, src, lbl, std_cat, _ in CATEGORY_MAPPINGS:
        if ind == industry and (source_system is None or src == source_system):
            if lbl.lower() == cleaned:
                return std_cat

    # Keyword match against standard categories and mapping labels
    for ind, _, lbl, std_cat, _ in CATEGORY_MAPPINGS:
        if ind == industry and lbl.lower() in cleaned:
            return std_cat

    for cat in valid_cats:
        if cat.lower() in cleaned or any(tok in cleaned for tok in cat.lower().split()):
            return cat

    return valid_cats[0]
