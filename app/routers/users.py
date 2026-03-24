from fastapi import APIRouter, HTTPException, status, Depends

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.user import UserCreate, UserUpdate, UserResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    _: dict = Depends(get_current_user),
):
    db = get_db()
    existing = await db.users.find_one({"user_id": payload.user_id})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User with user_id '{payload.user_id}' already exists",
        )
    doc = payload.model_dump()
    await db.users.insert_one(doc)
    return UserResponse(**doc)


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    _: dict = Depends(get_current_user),
):
    db = get_db()
    user = await db.users.find_one({"user_id": user_id})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    if updates:
        await db.users.update_one({"user_id": user_id}, {"$set": updates})

    updated = await db.users.find_one({"user_id": user_id})
    return UserResponse(user_id=updated["user_id"], name=updated["name"], status=updated["status"])


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    _: dict = Depends(get_current_user),
):
    db = get_db()
    user = await db.users.find_one({"user_id": user_id})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse(user_id=user["user_id"], name=user["name"], status=user["status"])
