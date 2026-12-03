import asyncio
import os

from pymongo import AsyncMongoClient

REWARDS = [
    {
        "code": "sweet_roll",
        "name": "Sweet Roll",
        "icon": "🍰",
        "cost": 3,
    },
    {
        "code": "confidence_blade",
        "name": "Blade of Confidence",
        "icon": "⚔️",
        "cost": 5,
    },
    {
        "code": "dragon",
        "name": "Buy a Dragon!",
        "icon": "🐉",
        "cost": 5,
    },
]

async def main():
    client = AsyncMongoClient(os.getenv("MONGO_URI"))

    try:
        rewards = client.myproject.rewards

        # Prevent multiple rewards with the same code
        await rewards.create_index("code", unique=True)

        for reward in REWARDS:
            await rewards.update_one(
                {"code": reward["code"]},
                {"$set": reward},
                upsert=True,
            )

        print("Rewards saved.")
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(main())
