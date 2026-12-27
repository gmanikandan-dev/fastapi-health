from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    customer: str = Field(min_length=1, max_length=80)
    item: str = Field(min_length=1, max_length=80)
    quantity: int = Field(default=1, ge=1, le=100)


class Order(OrderCreate):
    id: str
    status: str = "created"
