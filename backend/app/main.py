import os
from fastapi import FastAPI, HTTPException, Response
from contextlib import asynccontextmanager
from pymongo import AsyncMongoClient
from pymongo.collation import Collation
from pymongo.errors import DuplicateKeyError
from bson import ObjectId
from pydantic import BaseModel, EmailStr, StringConstraints
from typing import Annotated, Literal
from fastapi.middleware.cors import CORSMiddleware
from pwdlib import PasswordHash
import asyncio
import secrets
import hashlib
from datetime import UTC, datetime, timedelta

from app import settings

client = AsyncMongoClient(os.getenv("MONGO_URI"))
db = client.myproject
todos = db.todos
rewards = db.rewards
users = db.users
sessions = db.sessions
general = db.general

password_hash = PasswordHash.recommended()

@asynccontextmanager
async def prepare_database(app: FastAPI):
    # Usernames are unique and case-sensitive.
    await users.create_index(
        "username",
        unique=True,
        collation=Collation(locale="simple"),
        name="unique_username",
    )

    # Email addresses are unique and case-insensitive.
    await users.create_index(
        "email",
        unique=True,
        collation=Collation(locale="en", strength=2),
        name="unique_email",
    )

    yield

    await client.close()

app = FastAPI(lifespan=prepare_database)

# Allow cross-origin requests because the frontend and backend use different ports.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5174"],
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
    username: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=3,
            max_length=30,
            pattern=r"^[a-zA-Z0-9_]+$",
        )
    ]
    email: EmailStr
    password: Annotated[
        str,
        StringConstraints(
            min_length=5,
            max_length=30,
        )
    ]

# TODO
class LoginData(BaseModel):
    username: str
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
@app.post("/auth/register", status_code=201)
async def register(data: RegisterData):
    try:
        hashed_password = await asyncio.to_thread(
            password_hash.hash,
            data.password,
        )

        result = await users.insert_one({
            "username": data.username,
            "email": data.email,
            "password_hash": hashed_password,
        })
    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="An account with this username or email already exists.",
        )

    return {
        "id": str(result.inserted_id),
        "username": data.username,
        "email": data.email,
    }

@app.post("/auth/login")
async def login(data: LoginData, response: Response):
    user = await users.find_one({"username": data.username})

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
        )

    is_valid = await asyncio.to_thread(
        password_hash.verify,
        data.password,
        user["password_hash"],
    )

    if not is_valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
        )

    session_token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        session_token.encode()
    ).hexdigest()

    expires_at = datetime.now(UTC) + timedelta(days=7)

    await sessions.insert_one({
        "token_hash": token_hash,
        "user_id": user["_id"],
        "expires_at": expires_at,
    })

    response.set_cookie(
        key="session",
        value=session_token,
        httponly=True,
        secure=False,  # Local HTTP development only; use True with HTTPS.
        samesite="lax",
        path="/",
        expires=expires_at,
    )

    return {
        "user": {
            "id": str(user["_id"]),
            "username": user["username"]
        }
    }
