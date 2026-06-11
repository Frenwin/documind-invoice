import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def clear():
    client = AsyncIOMotorClient("mongodb://localhost:27017")
    db = client["documind"]
    r = await db["invoices"].delete_many({})
    print(f"Deleted {r.deleted_count} invoices")
    client.close()

asyncio.run(clear())
