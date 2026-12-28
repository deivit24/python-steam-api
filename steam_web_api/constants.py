API_BASE_URL = "https://api.steampowered.com"
API_APP_DETAILS_URL = "https://store.steampowered.com/api/appdetails"
API_APP_SEARCH_URL = "https://store.steampowered.com/search/suggest"
API_APP_WISHLIST = "https://api.steampowered.com/IWishlistService/GetWishlist/v1/"

# Seconds to wait for Steam before giving up
DEFAULT_TIMEOUT = 30.0
# GetPlayerSummaries accepts at most this many IDs per request
MAX_IDS_PER_SUMMARY_REQUEST = 100
# Store pages fetched at once when looking up discounts
MAX_DISCOUNT_WORKERS = 8
