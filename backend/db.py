import os
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv(Path(__file__).resolve().parent / ".env")

MONGO_URI = os.getenv("MONGO_URI", "").strip()
# A common .env typo is `MONGO_URI=MONGO_URI=mongodb...`.  Accept the
# accidentally repeated variable name so the API can still start, while the
# actual connection error (if any) remains visible through /api/health.
if MONGO_URI.startswith("MONGO_URI="):
    MONGO_URI = MONGO_URI.removeprefix("MONGO_URI=").strip()
MONGO_URI = MONGO_URI or None

# Keep the API process startable when configuration has not been created yet.
# Requests which need MongoDB will still fail until MONGO_URI is configured,
# while /api/health can explain the problem instead of the import crashing.
client = AsyncIOMotorClient(MONGO_URI or "mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=5000)
db = client[os.getenv("MONGO_DB", "jarvis")]

history = db["history"]   # har command ka log
apps = db["apps"]         # user ke custom app shortcuts
contacts = db["contacts"] # saved WhatsApp calling shortcuts
