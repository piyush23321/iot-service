from typing import Optional
from pydantic import BaseModel, Field, field_validator
from datetime import datetime, timezone


class IoTDataIngest(BaseModel):
    user_id: str = Field(..., min_length=1)
    metric_1: float = Field(..., ge=0, le=100, description="Must be between 0 and 100")
    metric_2: float = Field(..., ge=0, le=200, description="Must be between 0 and 200")
    metric_3: Optional[float] = None
    timestamp: int = Field(..., description="Unix timestamp, must not be in the future")

    @field_validator("timestamp")
    @classmethod
    def timestamp_not_in_future(cls, v):
        now = int(datetime.now(timezone.utc).timestamp())
        if v > now:
            raise ValueError("timestamp must not be in the future")
        return v


class IoTDataResponse(BaseModel):
    user_id: str
    metric_1: float
    metric_2: float
    metric_3: Optional[float]
    timestamp: int
