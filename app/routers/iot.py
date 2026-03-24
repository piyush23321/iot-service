from fastapi import APIRouter, HTTPException, status, Depends, Query
from typing import List

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.iot import IoTDataIngest, IoTDataResponse
from app.services.connection_manager import manager

router = APIRouter(tags=["iot"])


async def validate_user_active(user_id: str, db):
    user = await db.users.find_one({"user_id": user_id})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User '{user_id}' not found",
        )
    if user["status"] != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User '{user_id}' is not active",
        )
    return user


async def store_and_broadcast(data: IoTDataIngest, db):
    doc = data.model_dump()
    await db.iot_data.insert_one(doc)
    broadcast_data = {
        "metric_1": doc["metric_1"],
        "metric_2": doc["metric_2"],
        "metric_3": doc["metric_3"],
        "timestamp": doc["timestamp"],
    }
    await manager.broadcast(data.user_id, broadcast_data)
    return doc


@router.post("/iot/data", response_model=IoTDataResponse, status_code=status.HTTP_201_CREATED)
async def ingest_iot_data(
    payload: IoTDataIngest,
    _: dict = Depends(get_current_user),
):
    db = get_db()
    await validate_user_active(payload.user_id, db)
    doc = await store_and_broadcast(payload, db)
    return IoTDataResponse(**doc)


@router.get("/users/{user_id}/iot/latest", response_model=IoTDataResponse)
async def get_latest_iot(
    user_id: str,
    _: dict = Depends(get_current_user),
):
    db = get_db()
    await validate_user_active(user_id, db)
    record = await db.iot_data.find_one(
        {"user_id": user_id}, sort=[("timestamp", -1)]
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No data found for this user")
    return IoTDataResponse(**{k: record[k] for k in IoTDataResponse.model_fields})


@router.get("/users/{user_id}/iot/history", response_model=List[IoTDataResponse])
async def get_iot_history(
    user_id: str,
    limit: int = Query(default=50, ge=1, le=500),
    _: dict = Depends(get_current_user),
):
    db = get_db()
    await validate_user_active(user_id, db)
    cursor = db.iot_data.find({"user_id": user_id}, sort=[("timestamp", -1)]).limit(limit)
    records = await cursor.to_list(length=limit)
    return [IoTDataResponse(**{k: r[k] for k in IoTDataResponse.model_fields}) for r in records]
