from fastapi import FastAPI, Query
import cloudscraper
import urllib.parse

app = FastAPI()

# Create Cloudflare-bypass scraper
# Note: It's often better to instantiate this once globally
scraper = cloudscraper.create_scraper(
    browser={
        "browser": "chrome",
        "platform": "windows",
        "mobile": False
    }
)

# Placeholder for the missing getQuality function from your JS code
def get_quality(item):
    # TODO: Implement your actual quality logic here
    # This is just a dummy return to prevent errors
    return item.get("quality", "Unknown")

@app.get("/fetchAllInfo")
def fetch_all_info(term: str = Query(...)):
    try:
        # --- 1. Parse the Name (Logic from JS) ---
        # JS: req.query.term.split('%20').pop();
        # FastAPI automatically decodes URL params (e.g., "A%20B" becomes "A B").
        # If you strictly expect "%20" in the string, we assume the input might have spaces.
        
        # We handle both raw spaces or explicit %20 if passed literally
        term_cleaned = term.replace("%20", " ")
        last_initials = term_cleaned.split(" ")[-1]
        
        # JS: const playerName = lastInitials?.split('-').pop();
        player_name = last_initials.split("-")[-1] if last_initials else ""

        # --- 2. Fetch External APIs ---
        
        # Request A: EasySBC (formerly Fut.gg in your code)
        # JS: `https://api-fc26.easysbc.io/players?search=${playerName}`
        url_easysbc = f"https://api-fc26.easysbc.io/players?search={player_name}"
        
        # Request B: Futbin
        # JS: `https://www.futbin.com/players/search?query=${req.query.term}&year=26`
        # We need to ensure the term is URL encoded for the outgoing request
        encoded_term = urllib.parse.quote(term)
        url_futbin = f"https://www.futbin.com/players/search?query={encoded_term}&year=26"

        # Execute Requests using Cloudscraper
        # We use .json() directly, assuming success. In production, check .status_code first.
        resp_easysbc = scraper.get(url_easysbc).json()
        resp_futbin = scraper.get(url_futbin).json()

        # --- 3. Process Data ---

        # Extract 'players' from EasySBC response
        # JS: const {players:rareData} = jsonData;
        rare_data = resp_easysbc.get("players", [])
        
        # Futbin data
        # JS: const data = await response.json();
        data = resp_futbin

        # --- 4. Merge Logic (Replicating the .map and .find) ---
        merged_data = []

        if isinstance(data, list):
            for item in data:
                # Safe navigation (?. equivalent) using .get()
                # JS: item?.playerImage?.fixed?.url?.image1x
                image_url = (
                    item.get("playerImage", {})
                    .get("fixed", {})
                    .get("url", {})
                    .get("image1x")
                )
                
                # JS: item?.ratingSquare?.rating?.toString()
                rating = str(
                    item.get("ratingSquare", {})
                    .get("rating", "")
                )
                
                # JS: item?.version?.toLowerCase() === "normal" ? "Common" : item?.version
                raw_version = item.get("version", "")
                version = "Common" if raw_version.lower() == "normal" else raw_version
                
                # JS: getQuality(item)
                quality = get_quality(item)

                # JS: let find = rareData.find(...)
                found_item = None
                
                # Helper to check logic: imageUrl includes ID && rating matches
                def check_match(r_item, id_key):
                    r_id = str(r_item.get(id_key, ""))
                    r_rating = str(r_item.get("rating", ""))
                    # Check if image_url exists and contains the ID, and ratings match
                    return (image_url and f"{r_id}.png" in image_url) and (r_rating == rating)

                # First Pass: Check resourceId
                for r in rare_data:
                    if check_match(r, "resourceId"):
                        found_item = r
                        break
                
                # Second Pass: Check assetId if not found
                if not found_item:
                    for r in rare_data:
                        if check_match(r, "assetId"):
                            found_item = r
                            break

                # JS: if(find?.versionId?.toString() === "1") { version = "Rare"; }
                if found_item and str(found_item.get("versionId", "")) == "1":
                    version = "Rare"

                # Construct the final object
                # JS: return find ? {...item, quality..., rarityName...} : {...item, quality...}
                processed_item = item.copy() # Shallow copy like {...item}
                processed_item["quality"] = quality
                
                if found_item:
                    processed_item["rarityName"] = version
                    processed_item["rarityId"] = found_item.get("versionId")
                else:
                    # Logic implicitly leaves version as whatever it was set to above (Common/Original)
                    # if you strictly want to override it only when found, adjust here.
                    # Based on JS code: `version` variable is local to the map, but not assigned to item unless found?
                    # Actually, looking at JS: `return find ? ...rarityName:version`
                    # If NOT found, JS returns {...item, quality}. It does NOT return `rarityName`.
                    pass 

                merged_data.append(processed_item)

        return merged_data

    except Exception as e:
        print(f"Error: {e}")
        return {"error": "Error fetching data", "details": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
