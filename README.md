# Production-Hardened AI Surveillance System

A secure, high-performance, real-time AI surveillance system that processes video feeds to track personnel, detect zone intrusions, compute loitering durations, flag PPE violations, dispatch SMS alerts, and aggregate security metrics onto a premium React dashboard.

## 🏗️ System Architecture

- **AI Inference Engine** (`inference.py`): YOLOv8 object detection combined with ByteTrack tracking, running automated alert logic with fail-safe database recovery.
- **REST API Server** (`backend.py`): FastAPI backend leveraging Motor for non-blocking asynchronous MongoDB integrations, O(1) single-trip `$facet` statistics queries, and API Key authentication.
- **Web Dashboard** (`/dashboard`): React 19 SPA featuring localized search/severity filters, real-time state synchronization, glassmorphism cards, and system status indicators.

---

## ⚙️ Prerequisites

- **Python** (version 3.12+ recommended)
- **Node.js** (version 18+ or 24+ LTS)
- **MongoDB** (running locally on port 27017 or a custom hosted instance)
- **Twilio Account** (optional, for SMS notifications)

---

## 🚀 Getting Started

### 1. Configure the Environment
Create a `.env` file in the root directory to store credentials and connection URLs securely (refer to the committed `.gitignore` for safety):

```ini
# Twilio Config (For SMS notifications on High Severity alarms)
TWILIO_SID=AC...your_twilio_sid...
TWILIO_TOKEN=your_auth_token
TWILIO_FROM=+1XXXXXXXXXX
TWILIO_TO=+91XXXXXXXXXX

# MongoDB Config
MONGO_URI=mongodb://localhost:27017
DB_NAME=surveillance

# FastAPI Config
API_PORT=8000
API_KEY=surveillance_secret_key_2026
DASHBOARD_URL=http://localhost:5173
```

### 2. Set Up the Python Virtual Environment
Run the following commands from the project root to configure the virtual environment and install pinned dependencies:

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On Linux/macOS:
source .venv/bin/activate

# Upgrade pip and install dependencies
pip install -r requirements.txt
```

### 3. Run the FastAPI Backend
Start the FastAPI server using `uvicorn`. The application lifespan automatically verifies MongoDB connectivity and configures the required indexes:

```bash
uvicorn backend:app --port 8000
```
*Note: If MongoDB is offline, the API will log a critical warning after a 3-second timeout and start up anyway. Protected routes will return a connection exception without crashing the server process.*

### 4. Run the React Dashboard
Install front-end dependencies and launch Vite's local dev server:

```bash
cd dashboard
npm install
npm run dev
```
Open `http://localhost:5173/` in your browser. The dashboard will automatically fetch metrics and tables using the `API_KEY` defined in `.env`.

### 5. Launch the Surveillance Pipeline
Start the video processing pipeline. On the first run, if `zone.json` is missing or malformed, a window will pop up prompting you to draw the polygon boundary on the initial frame:

```bash
python inference.py
```
- **Redrawing Zone**: Press **`R`** during video execution to clear the zone polygon and restart.
- **Quitting Feed**: Press **`Q`** to close the video canvas and shut down the pipeline.
- **Failover**: If MongoDB goes down, the pipeline will display a warning and continue printing alerts to the console without interrupting the video feed.

---

## 🛠️ Security & Architecture Details

- **Secrets Isolation**: Twilio credentials and MongoDB URIs are loaded dynamically via `python-dotenv`, keeping credentials out of source history.
- **Async Operations**: SMS dispatches are offloaded to background daemon threads to prevent frame lags.
- **Fast Aggregations**: The backend `/incidents/stats` endpoint uses a single `$facet` query, replacing multiple collection counts.
- **Endpoint Guarding**: REST endpoints require an `X-API-Key` header, which the React client appends to Axios requests.
