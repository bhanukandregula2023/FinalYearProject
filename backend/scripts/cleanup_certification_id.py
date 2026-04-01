import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def cleanup():
    print("Connecting to MongoDB...")
    client = AsyncIOMotorClient("mongodb://localhost:27017")  # Adjust URL if using Atlas
    db = client["can_ids_db"]  # Adjust DB name if different
    
    # Remove certification_id from all user documents unconditionally
    result = await db.users.update_many(
        {}, 
        {"$unset": {"certification_id": ""}}
    )
    
    print(f"Cleanup complete. Modified {result.modified_count} user documents.")

if __name__ == "__main__":
    asyncio.run(cleanup())
