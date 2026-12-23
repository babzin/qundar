from pydantic import BaseModel, Field


class ApiError(BaseModel):
    code: str = Field(min_length=1, max_length=80)
    message: str = Field(min_length=1, max_length=300)
    details: list[dict[str, str]] | None = None


class ApiErrorResponse(BaseModel):
    error: ApiError
    request_id: str
