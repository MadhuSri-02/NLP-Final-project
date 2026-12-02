# TravelSage — Host-ready NLP Smart Travel Website

TravelSage combines NLP review analysis, EV/fuel-stop discovery, hotels, attractions, food places, a live interactive map, and a starter itinerary planner.

## Tech stack
- Frontend: React + Vite + Tailwind CSS + Leaflet
- Backend: Python Flask + VADER NLP
- Map tiles: OpenStreetMap
- Place discovery: Nominatim geocoding + Overpass API
- Hosting: Vercel (frontend) + Render (backend)

## Run locally

### Backend (Terminal 1)
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
API health: http://localhost:5000/api/health

### Frontend (Terminal 2)
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

## Deploy backend to Render
1. Push this project to a GitHub repository.
2. In Render, create **New + Web Service** and connect the repository.
3. Set **Root Directory** to `backend`.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn app:app`
6. Add environment variable `FRONTEND_ORIGIN` with your deployed Vercel URL (for a first test, `*` is permissive; set your exact frontend origin after deployment).
7. Deploy and copy the Render service URL, e.g. `https://your-api.onrender.com`.

## Deploy frontend to Vercel
1. In Vercel, import the same GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Framework preset: Vite.
4. Add environment variable `VITE_API_URL` = your Render backend URL (no trailing slash).
5. Deploy. If you change the environment variable, redeploy the frontend.

## APIs and limitations
- Nominatim finds the destination coordinates.
- Overpass API retrieves OpenStreetMap objects around the destination.
- Leaflet displays those places on the website map; users can also browse the matching list.
- EV mode searches mapped charging stations; Petrol/Diesel mode searches mapped fuel stations.
- OpenStreetMap listings can be incomplete or out of date. The public data does not reliably provide live charger availability, working status, prices, connector compatibility, or hotel room inventory.
- Hotel cards link to a Booking.com destination search. This is a search link, not a booking integration or reservation.
- The itinerary generator currently uses templates; it is not an LLM itinerary model.
- Public Nominatim and Overpass endpoints have fair-use limits. Avoid rapid repeated requests and do not use them as a high-volume production backend. For a larger deployment, use a hosted geocoding/places provider or your own OSM infrastructure.
- OSM data attribution is displayed in the map.

## Suggested project explanation
"TravelSage is an NLP-powered smart travel assistant. It analyzes traveler reviews using VADER sentiment analysis, extracts frequently mentioned keywords, and helps users discover EV charging or fuel stations, hotels, restaurants and attractions through OpenStreetMap data. Leaflet presents the results as an interactive map alongside a location list, while a trip planner creates a day-wise starter itinerary."
