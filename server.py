from fastapi import FastAPI, Query
import cloudscraper

app = FastAPI()

# Create Cloudflare-bypass scraper
scraper = cloudscraper.create_scraper(
    browser={
        "browser": "chrome",
        "platform": "windows",
        "mobile": False
    }
)

@app.get("/futgg")
def futgg_search(name: str = Query(...)):
    try:
        url = f"https://www.fut.gg/api/fut/players/v2/search/?name={name}"

        response = scraper.get(url)

        # If FUT.GG blocks, HTML will return instead of JSON
        if response.headers.get("content-type", "").startswith("text/html"):
            return {"error": "Cloudflare blocked. But scraper should handle this. Try again."}

        return response.json()

    except Exception as e:
        return {"error": str(e)}
