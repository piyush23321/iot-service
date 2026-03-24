from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.core.security import verify_password, create_access_token, hash_password
from app.database import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class SignupRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest):
    db = get_db()
    existing = await db.auth_users.find_one({"username": payload.username})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )
    hashed = hash_password(payload.password)
    await db.auth_users.insert_one({"username": payload.username, "password": hashed})
    return {"message": "Account created successfully"}


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest):
    db = get_db()
    user = await db.auth_users.find_one({"username": payload.username})
    if not user or not verify_password(payload.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token(data={"sub": payload.username})
    return TokenResponse(access_token=token)
