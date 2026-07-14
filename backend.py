import os
import logging
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Security, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from motor.motor_asyncio import AsyncIOMotorClient
import config

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("surveillance-backend")

# Initialize MongoDB client
mongo_client = AsyncIOMotorClient(config.MONGO_URI, serverSelectionTimeoutMS=3000)
db = mongo_client[config.DB_NAME]

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connection validation on startup
    try:
        await db.command("ping")
        logger.info("Successfully connected to MongoDB.")
        
        # Create indexes
        await db.incidents.create_index([("timestamp", -1)])
        await db.incidents.create_index("severity")
        logger.info("MongoDB indexes verified/created.")
    except Exception as e:
        logger.critical(f"Failed to connect to MongoDB on startup: {e}")
    yield
    # Cleanup on shutdown
    mongo_client.close()
    logger.info("MongoDB client connection closed.")

app = FastAPI(
    title="Surveillance System Backend",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Policy - restrict to dashboard origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.DASHBOARD_URL, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Key Authentication Setup
API_KEY_HEADER_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_HEADER_NAME, auto_error=False)

async def verify_api_key(api_key: str = Security(api_key_header)):
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key missing. Please provide the X-API-Key header."
        )
    if api_key != config.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API Key."
        )
    return api_key

# Health Check route (unprotected)
@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    try:
        await db.command("ping")
        return {
            "status": "healthy",
            "mongodb": "connected",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "mongodb": f"disconnected: {str(e)}",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

# Protected Routes
@app.get("/incidents", dependencies=[Depends(verify_api_key)])
async def get_incidents():
    incidents = []
    try:
        cursor = db.incidents.find().sort("timestamp", -1).limit(50)
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            doc["timestamp"] = doc["timestamp"].isoformat()
            incidents.append(doc)
    except Exception as e:
        logger.error(f"Error fetching incidents: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error reading database."
        )
    return incidents

@app.get("/incidents/stats", dependencies=[Depends(verify_api_key)])
async def get_stats():
    try:
        pipeline = [
            {
                "$group": {
                    "_id": "$severity",
                    "count": {"$sum": 1}
                }
            }
        ]
        cursor = db.incidents.aggregate(pipeline)
        results = await cursor.to_list(length=None)
        
        stats = {"total": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for item in results:
            sev = item.get("_id")
            count = item.get("count", 0)
            if sev in ["HIGH", "MEDIUM", "LOW"]:
                stats[sev] = count
                stats["total"] += count
        return stats
    except Exception as e:
        logger.error(f"Error calculating stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error computing stats."
        )