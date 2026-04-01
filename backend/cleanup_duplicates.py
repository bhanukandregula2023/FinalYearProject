import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

async def remove_duplicates():
    # Load env for proper connection
    load_dotenv()
    mongodb_url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    db_name = os.getenv("DATABASE_NAME", "can_ids")

    print(f"Connecting to MongoDB at {mongodb_url} (db: {db_name})...")
    client = AsyncIOMotorClient(mongodb_url)
    db = client[db_name]

    # --- Users: Deduplicate by email ---
    print("\n--- Deduplicating Users by Email ---")
    pipeline = [
        {"$group": {"_id": "$email", "count": {"$sum": 1}, "docs": {"$push": "$_id"}}},
        {"$match": {"count": {"$gt": 1}}}
    ]
    cursor = db.users.aggregate(pipeline)
    async for dup in cursor:
        email = dup["_id"]
        # Keep the first, delete the rest
        docs_to_delete = dup["docs"][1:]
        print(f"Found {dup['count']} users with email {email}. Deleting {len(docs_to_delete)}.")
        await db.users.delete_many({"_id": {"$in": docs_to_delete}})

    # --- Vehicles: Deduplicate by vehicle_id ---
    print("\n--- Deduplicating Vehicles by vehicle_id ---")
    v_id_pipeline = [
        {"$group": {"_id": "$vehicle_id", "count": {"$sum": 1}, "docs": {"$push": "$_id"}}},
        {"$match": {"count": {"$gt": 1}}}
    ]
    cursor = db.vehicles.aggregate(v_id_pipeline)
    async for dup in cursor:
        vid = dup["_id"]
        docs_to_delete = dup["docs"][1:]
        print(f"Found {dup['count']} vehicles with vehicle_id {vid}. Deleting {len(docs_to_delete)}.")
        await db.vehicles.delete_many({"_id": {"$in": docs_to_delete}})

    # --- Vehicles: Deduplicate by vin_number ---
    print("\n--- Deduplicating Vehicles by vin_number ---")
    vin_pipeline = [
        {"$group": {"_id": "$vin_number", "count": {"$sum": 1}, "docs": {"$push": "$_id"}}},
        {"$match": {"count": {"$gt": 1}}}
    ]
    cursor = db.vehicles.aggregate(vin_pipeline)
    async for dup in cursor:
        vin = dup["_id"]
        docs_to_delete = dup["docs"][1:]
        print(f"Found {dup['count']} vehicles with vin_number {vin}. Deleting {len(docs_to_delete)}.")
        await db.vehicles.delete_many({"_id": {"$in": docs_to_delete}})

    print("\nCleanup complete!")

if __name__ == "__main__":
    asyncio.run(remove_duplicates())
