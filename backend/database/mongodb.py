import os

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv()

client = AsyncIOMotorClient(
    os.getenv("MONGO_URL", "mongodb://localhost:27017"),
    serverSelectionTimeoutMS=10000,
)
database = client["smart_workspace_manager"]

workspace_collection = database["workspaces"]
user_collection = database["users"]
topic_collection = database["topics"]
