CITIES = [
    "Mumbai",
    "Delhi",
    "Bangalore",
    "Hyderabad",
    "Chennai",
    "Pune",
    "Kolkata",
    "Ahmedabad",
    "Jaipur",
    "Lucknow",
]

CATEGORIES = [
    "Plumbers",
    "Electricians",
    "Carpenters",
    "Painters",
    "AC Repair",
    "Pest Control",
    "Packers and Movers",
    "Car Repair",
    "Tutors",
    "Caterers",
]

PLATFORMS = [
    "google_maps",
    "justdial",
    "sulekha",
    "indiamart",
    "tradeindia",
]

# Delay ranges in seconds
PAGE_DELAY_MIN = 5
PAGE_DELAY_MAX = 15
DETAIL_DELAY_MIN = 2
DETAIL_DELAY_MAX = 6

# Pagination
MAX_PAGES_PER_SEARCH = 5
MAX_RESULTS_PER_PLATFORM = 100

# Retry
MAX_RETRIES = 3
RETRY_BASE_DELAY = 5

# Output
OUTPUT_DIR = "output"
OUTPUT_FILE = "businesses_no_website.csv"

# Dedup
FUZZY_NAME_THRESHOLD = 0.85

# Browser
HEADLESS = True
