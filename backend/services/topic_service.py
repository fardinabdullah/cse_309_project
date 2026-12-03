"""Topics belong to a workspace. Each has one category and a list of papers."""

from database.mongodb import topic_collection


async def add_topic(workspace_id: str, topic: str, category: str, paper: dict) -> None:
    key = {"workspace_id": workspace_id, "topic": topic}
    await topic_collection.update_one(key, {"$set": {"category": category}}, upsert=True)
    await topic_collection.update_one(
        {**key, "papers.id": {"$ne": paper["file_id"]}},
        {"$push": {"papers": {"id": paper["file_id"], "title": paper["title"]}}},
    )


async def move_topic(workspace_id: str, topic: str, category: str) -> bool:
    result = await topic_collection.update_one(
        {"workspace_id": workspace_id, "topic": topic}, {"$set": {"category": category}}
    )
    return result.matched_count > 0


async def get_topics_by_category(workspace_id: str) -> dict:
    grouped = {"hard": {}, "moderate": {}, "easy": {}}
    async for item in topic_collection.find({"workspace_id": workspace_id}):
        if item.get("papers"):
            grouped[item["category"]][item["topic"]] = {"papers": item["papers"]}
    return grouped
