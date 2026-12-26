
from pydantic import BaseModel, Field
from typing import Optional


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)


class SubcategoryCreate(BaseModel):
    category_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=50)


class ExpenseCreate(BaseModel):
    amount: float = Field(gt=0)
    category_id: int = Field(gt=0)
    subcategory_id: Optional[int] = Field(default=None, gt=0)
    description: str = Field(min_length=1, max_length=200)
    expense_date: str
    payment_method: str = "Unknown"
    notes: str = Field(default="", max_length=500)
