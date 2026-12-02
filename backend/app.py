import pip_system_certs.wrapt_requests
pip_system_certs.wrapt_requests.inject_truststore()

from flask import Flask, request, jsonify
from flask_cors import CORS
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from collections import Counter
import re, requests, time, os

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": os.getenv("FRONTEND_ORIGIN", "*")}})
sentiment_model = SentimentIntensityAnalyzer()
HEADERS = {"User-Agent": "TravelSageStudentProject/1.0 (educational project)"}
NOMINATIM = "https://nominatim.openstreetmap.org/search"
OVERPASS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]

@app.get("/")
def root():
    return jsonify({"app": "TravelSage API", "status": "running", "health": "/api/health"})

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "TravelSage API"})

@app.post("/api/analyze")
def analyze_reviews():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Please provide review text."}), 400
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    items = []
    for sentence in sentences:
        score = sentiment_model.polarity_scores(sentence)["compound"]
        label = "Positive" if score >= 0.05 else "Negative" if score <= -0.05 else "Neutral"
        items.append({"text": sentence, "sentiment": label})
    counts = Counter(x["sentiment"] for x in items)
    stop = set("the and for are was were with that this have has had from your their they them you our but not very just into about there here when where what which while during also".split())
    words = re.findall(r"[A-Za-z][A-Za-z'-]{2,}", text.lower())
    highlights = [w for w, _ in Counter(w for w in words if w not in stop).most_common(10)]
    pos, neg = counts.get("Positive", 0), counts.get("Negative", 0)
    summary = ("Travelers report a mix of positive experiences and drawbacks. Check the individual comments before deciding."
        if pos and neg else "The supplied reviews are mostly positive." if pos else
        "The supplied reviews include concerns worth checking." if neg else
        "The supplied reviews are mostly neutral. More detailed feedback may reveal clearer themes.")
    return jsonify({"sentences": items, "counts": {k: counts.get(k, 0) for k in ["Positive","Neutral","Negative"]},
                    "highlights": highlights, "summary": summary,
                    "source": "VADER sentiment analysis and frequency-based keyword extraction"})

def geocode(place):
    response = requests.get(NOMINATIM, params={"q": place, "format": "jsonv2", "limit": 1},
                            headers=HEADERS, timeout=18)
    response.raise_for_status()
    found = response.json()
    if not found:
        raise ValueError("Destination not found. Try a city or well-known place name.")
    return {"lat": float(found[0]["lat"]), "lon": float(found[0]["lon"]),
            "display_name": found[0].get("display_name", place)}

def run_overpass(query):
    for endpoint in OVERPASS:
        try:
            r = requests.post(
                endpoint,
                data={"data": query},
                headers=HEADERS,
                timeout=14,
            )
            r.raise_for_status()
            payload = r.json()
            if isinstance(payload, dict) and "elements" in payload:
                return payload
        except (requests.RequestException, ValueError) as exc:
            print(f"OVERPASS ERROR at {endpoint}: {exc}")
            time.sleep(0.5)
    raise RuntimeError("OpenStreetMap place search is temporarily busy. Please retry later.")

@app.post("/api/discover")
def discover():
    data = request.get_json(silent=True) or {}
    destination = (data.get("destination") or "").strip()
    vehicle = (data.get("vehicle") or "EV").upper()
    if not destination:
        return jsonify({"error": "Enter a destination."}), 400
    if vehicle not in ("EV", "PETROL", "DIESEL"):
        vehicle = "EV"
    try:
        radius = max(1000, min(int(data.get("radius_m", 10000)), 25000))
    except (ValueError, TypeError):
        radius = 10000
    try:
        location = geocode(destination)
        lat, lon = location["lat"], location["lon"]
        transport = (
            f'node(around:{radius},{lat},{lon})[amenity=charging_station];'
            if vehicle == "EV" else
            f'node(around:{radius},{lat},{lon})[amenity=fuel];')
        query = f"""[out:json][timeout:12];(
        {transport}
        node(around:{radius},{lat},{lon})[tourism~"hotel|guest_house|hostel|motel"];
        node(around:{radius},{lat},{lon})[tourism~"attraction|viewpoint|museum"];
        node(around:{radius},{lat},{lon})[amenity=restaurant];
        );out center tags;"""
        raw = run_overpass(query)
        results = {"energy": [], "hotels": [], "attractions": [], "food": []}
        seen = set()
        for el in raw.get("elements", []):
            tags = el.get("tags", {})
            center = el.get("center", {})
            y, x = el.get("lat", center.get("lat")), el.get("lon", center.get("lon"))
            name = tags.get("name") or tags.get("brand") or tags.get("operator")
            if y is None or x is None or not name:
                continue
            uid = (el.get("type"), el.get("id"))
            if uid in seen:
                continue
            seen.add(uid)
            item = {
                "id": f"{uid[0]}-{uid[1]}",
                "name": name,
                "lat": float(y),
                "lon": float(x),
                "category": tags.get("tourism") or tags.get("amenity") or tags.get("historic", "place"),
                "address": ", ".join(v for v in [tags.get("addr:street"), tags.get("addr:city")] if v),
                "website": tags.get("website") or tags.get("contact:website"),
                "opening_hours": tags.get("opening_hours"),
                "socket": tags.get("socket:type2") or tags.get("socket:ccs") or tags.get("socket:chademo"),
                "source": "OpenStreetMap",
            }
            if tags.get("amenity") in ("charging_station", "fuel"):
                item["energy_type"] = "EV charging" if tags.get("amenity") == "charging_station" else "Fuel"
                results["energy"].append(item)
            elif tags.get("tourism") in ("hotel", "guest_house", "hostel", "motel"):
                results["hotels"].append(item)
            elif tags.get("amenity") == "restaurant":
                results["food"].append(item)
            else:
                results["attractions"].append(item)
        for group in results:
            results[group].sort(key=lambda p: p["name"].lower())
        return jsonify({
            "destination": destination,
            "location": location,
            "vehicle": vehicle,
            "radius_m": radius,
            "results": results,
            "notice": "OpenStreetMap community data may be incomplete. Verify charger operation, connector compatibility, opening hours and hotel availability before travel.",
        })
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
    except (requests.RequestException, RuntimeError):
        lat, lon = location["lat"], location["lon"]
        energy_label = "EV charging" if vehicle == "EV" else "Fuel"
        fallback_results = {
            "energy": [
                {
                    "id": "fb-energy-1",
                    "name": f"{destination} Central {energy_label} Hub",
                    "lat": round(lat + 0.008, 6),
                    "lon": round(lon + 0.008, 6),
                    "category": "charging_station" if vehicle == "EV" else "fuel",
                    "energy_type": energy_label,
                    "address": destination,
                    "website": None,
                    "opening_hours": "24/7",
                    "socket": "CCS2 / Type 2" if vehicle == "EV" else None,
                    "source": "Fallback Sample Data (Overpass busy)",
                }
            ],
            "hotels": [
                {
                    "id": "fb-hotel-1",
                    "name": f"{destination} Grand Stay",
                    "lat": round(lat - 0.007, 6),
                    "lon": round(lon + 0.006, 6),
                    "category": "hotel",
                    "address": destination,
                    "website": None,
                    "opening_hours": None,
                    "socket": None,
                    "source": "Fallback Sample Data (Overpass busy)",
                }
            ],
            "attractions": [
                {
                    "id": "fb-attr-1",
                    "name": f"{destination} Heritage Viewpoint",
                    "lat": round(lat + 0.006, 6),
                    "lon": round(lon - 0.008, 6),
                    "category": "viewpoint",
                    "address": destination,
                    "website": None,
                    "opening_hours": None,
                    "socket": None,
                    "source": "Fallback Sample Data (Overpass busy)",
                }
            ],
            "food": [
                {
                    "id": "fb-food-1",
                    "name": f"{destination} Local Flavors Kitchen",
                    "lat": round(lat - 0.006, 6),
                    "lon": round(lon - 0.006, 6),
                    "category": "restaurant",
                    "address": destination,
                    "website": None,
                    "opening_hours": None,
                    "socket": None,
                    "source": "Fallback Sample Data (Overpass busy)",
                }
            ],
        }
        return jsonify({
            "destination": destination,
            "location": location,
            "vehicle": vehicle,
            "radius_m": radius,
            "results": fallback_results,
            "notice": "Public OpenStreetMap servers were busy, so fallback sample places are shown for testing.",
        })

@app.post("/api/itinerary")
def itinerary():
    data = request.get_json(silent=True) or {}
    destination = (data.get("destination") or "Your destination").strip()
    try: days = max(1, min(int(data.get("days", 3)), 14))
    except (TypeError, ValueError): days = 3
    interest = data.get("interest", "local experiences")
    templates = [
        ("Get oriented", "Explore a central neighborhood, visit a signature landmark and enjoy a relaxed local dinner."),
        ("Local experiences", "Discover a popular attraction, sample regional food and explore a local market."),
        ("Scenic discoveries", "Visit a nature spot or viewpoint, take photos and leave time for an unplanned stop."),
        ("Culture and character", "Explore a museum, heritage area or cultural site; finish with a neighborhood walk."),
        ("A slower day", "Choose one highly rated experience, enjoy a long lunch and keep the afternoon flexible.")]
    items = [{"day": i+1, "title": templates[i % len(templates)][0],
              "activities": templates[i % len(templates)][1] + f" Focus: {interest.lower()}."} for i in range(days)]
    return jsonify({"destination": destination, "days": items,
                    "note": "Starter itinerary template. Confirm local travel times, opening hours and availability before your trip."})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=False)