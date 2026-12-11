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
# Uploaded files live in the database, because a free Render server loses its disk
# whenever it restarts.
file_collection = database["files"]
# The text of each PDF page, saved at upload so search doesn't reopen every PDF
text_collection = database["paper_texts"]
# Messages sent from the app's Feedback button; read them in MongoDB Atlas
feedback_collection = database["feedback"]
