import argparse
import asyncio
import os

from pymongo import AsyncMongoClient


async def main(username: str, apply: bool):
    client = AsyncMongoClient(os.environ["MONGO_URI"])

    try:
        db = client.myproject

        user = await db.users.find_one({"username": username})
        if user is None:
            raise SystemExit(f"User not found: {username}")

        # Only tasks without an owner.
        query = {"user_id": {"$exists": False}}

        count = await db.todos.count_documents(query)
        print(f"Tasks without an owner: {count}")
        print(f"Target user: {user['username']} ({user['_id']})")

        if not apply:
            print("Preview only. Run with --apply to update tasks.")
            return

        result = await db.todos.update_many(
            query,
            {"$set": {"user_id": user["_id"]}},
        )

        print(f"Tasks updated: {result.modified_count}")
    finally:
        await client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("username")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    asyncio.run(main(args.username, args.apply))
