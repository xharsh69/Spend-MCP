
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from typing import Optional

from .database import init_db
from .schemas import (
    CategoryCreate,
    SubcategoryCreate,
    ExpenseCreate
)
from . import services


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Spend API",
    description="Personal expense management backend",
    version="2.0.0",
    lifespan=lifespan
)


def handle_error(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# -----------------------------
# ROOT
# -----------------------------

@app.get("/")
def home():
    return {
        "message": "Spend API is running",
        "version": "2.0.0"
    }


# -----------------------------
# CATEGORIES
# -----------------------------

@app.post("/categories", status_code=201)
def create_category(data: CategoryCreate):
    return handle_error(services.create_category, data.name)


@app.get("/categories")
def get_categories():
    return services.list_categories()


# -----------------------------
# SUBCATEGORIES
# -----------------------------

@app.post("/subcategories", status_code=201)
def create_subcategory(data: SubcategoryCreate):
    return handle_error(
        services.create_subcategory,
        data.category_id,
        data.name
    )


# -----------------------------
# EXPENSES
# -----------------------------

@app.post("/expenses", status_code=201)
def create_expense(data: ExpenseCreate):
    return handle_error(
        services.add_expense,
        amount=data.amount,
        category_id=data.category_id,
        subcategory_id=data.subcategory_id,
        description=data.description,
        expense_date=data.expense_date,
        payment_method=data.payment_method,
        notes=data.notes
    )


@app.get("/expenses")
def get_expenses(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category_id: Optional[int] = Query(default=None, gt=0),
    subcategory_id: Optional[int] = Query(default=None, gt=0),
    limit: int = Query(default=50, ge=1, le=500)
):
    return handle_error(
        services.get_expenses,
        start_date,
        end_date,
        category_id,
        subcategory_id,
        limit
    )


@app.get("/expenses/search")
def search_expenses(
    keyword: str,
    limit: int = Query(default=50, ge=1, le=500)
):
    return handle_error(services.search_expenses, keyword, limit)


@app.delete("/expenses/{expense_id}")
def remove_expense(expense_id: int):
    return handle_error(services.delete_expense, expense_id)


# -----------------------------
# ANALYTICS
# -----------------------------

@app.get("/analytics/summary")
def get_summary(start_date: str, end_date: str):
    return handle_error(
        services.spending_summary,
        start_date,
        end_date
    )


@app.get("/analytics/categories")
def get_category_summary(start_date: str, end_date: str):
    return handle_error(
        services.category_summary,
        start_date,
        end_date
    )
