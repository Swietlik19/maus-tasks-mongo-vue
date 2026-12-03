import os
from fastapi import FastAPI, HTTPException
from pymongo import AsyncMongoClient
from bson import ObjectId
from pydantic import BaseModel, StringConstraints
from typing import Annotated, Literal
from fastapi.middleware.cors import CORSMiddleware
import app.settings as settings

app = FastAPI()
client = AsyncMongoClient(os.getenv("MONGO_URI"))
db = client.myproject
todos = db.todos
rewards = db.rewards
users = db.users
general = db.general

# CORS, Т.к. порты разные, чтобы не было проблем в браузере
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5174"],  # или ["*"] для разработки
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Todo(BaseModel):
    title: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=80,
        )
    ]
    complexity: Literal["Low", "Medium", "High"]
    done: bool = False

class TodoUpdate(BaseModel):
    title: str | None = None
    complexity: str | None = None
    done: bool | None = None

class RegisterData(BaseModel):
    username: str
    email: str
    password: str

# Calculate total crystals earned from completed tasks.
# TODO: add calculations after buying something
async def crystals_count(items):
    return sum(
        settings.CRYSTALS_BY_COMPLEXITY[item["complexity"]]
        for item in items
        if item["done"]
    )

# todos
@app.get("/todos")
async def list_todos():
    items = await todos.find().to_list()
    for item in items:
        item["_id"] = str(item["_id"])
        item["crystals"] = settings.CRYSTALS_BY_COMPLEXITY[item["complexity"]]

    crystals = await crystals_count(items)
    return items, crystals

@app.post("/todos")
async def create_todo(todo: Todo):
    await todos.insert_one(todo.model_dump())
    return {"ok": True}

@app.patch("/todos/{todo_id}")
async def update_status(todo: TodoUpdate, todo_id: str):
    result = await todos.update_one(
        {"_id": ObjectId(todo_id)},
        {"$set": todo.model_dump(exclude_unset=True)}
    )

    if result.matched_count == 0:
        raise HTTPException(404, "Not found")
    return {"ok": True}

@app.delete("/todos/{todo_id}")
async def delete_todo(todo_id: str):
    res = await todos.delete_one({"_id": ObjectId(todo_id)})
    if res.deleted_count == 0:
        raise HTTPException(404, "Not found")
    return {"ok": True}

# rewards
@app.get("/rewards")
async def list_rewards():
    items = await rewards.find().to_list()
    for item in items:
        item["_id"] = str(item["_id"])
    return items

# auth form
@app.post("/auth/register")
async def register(data: RegisterData):

    result = await users.insert_one({
        "username": data.username,
        "email": data.email,
        "password": data.password,
    })

    return {
        "id": str(result.inserted_id),
        "username": data.username,
        "email": data.email,
    }
