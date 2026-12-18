from pydantic import BaseModel


class CareerSelectRequest(BaseModel):
    role_id: str
