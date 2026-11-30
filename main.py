from collections import defaultdict
from dataclasses import asdict, dataclass
from enum import Enum

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="Expense Tracker API")


class ExpenseCategory(str, Enum):
    FOOD = "Food"
    TRANSPORT = "Transport"
    HOUSING = "Housing"
    UTILITIES = "Utilities"
    GROCERIES = "Groceries"
    HEALTHCARE = "Healthcare"
    ENTERTAINMENT = "Entertainment"
    SHOPPING = "Shopping"


@dataclass(frozen=True)
class Expense:
    id: int
    date: str
    amount: float
    category: ExpenseCategory
    subcategory: str = ""
    note: str = ""


class ExpenseCreate(BaseModel):
    date: str = Field(..., min_length=10, max_length=10, description="YYYY-MM-DD")
    amount: float = Field(..., gt=0)
    category: ExpenseCategory
    subcategory: str = ""
    note: str = ""


class ExpenseResponse(BaseModel):
    id: int
    date: str
    amount: float
    category: ExpenseCategory
    subcategory: str
    note: str


class ExpenseSummary(BaseModel):
    start_date: str | None
    end_date: str | None
    count: int
    total_amount: float
    by_category: dict[str, float]


expenses: list[Expense] = []
next_id = 1


def _filter_by_date_range(
    records: list[Expense],
    start_date: str | None,
    end_date: str | None,
) -> list[Expense]:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date must be earlier than or equal to end_date",
        )

    filtered: list[Expense] = []
    for item in records:
        if start_date and item.date < start_date:
            continue
        if end_date and item.date > end_date:
            continue
        filtered.append(item)
    return filtered


@app.post("/add_expense", response_model=ExpenseResponse, status_code=201)
def add_expense(payload: ExpenseCreate) -> ExpenseResponse:
    global next_id

    expense = Expense(
        id=next_id,
        date=payload.date,
        amount=payload.amount,
        category=payload.category,
        subcategory=payload.subcategory,
        note=payload.note,
    )
    expenses.append(expense)
    next_id += 1
    return ExpenseResponse(**asdict(expense))


@app.get("/expenses", response_model=list[ExpenseResponse])
def list_expenses(
    start_date: str | None = Query(default=None, description="Inclusive YYYY-MM-DD"),
    end_date: str | None = Query(default=None, description="Inclusive YYYY-MM-DD"),
) -> list[ExpenseResponse]:
    matched = _filter_by_date_range(expenses, start_date, end_date)
    return [ExpenseResponse(**asdict(item)) for item in matched]


@app.get("/summarize_expense", response_model=ExpenseSummary)
def summarize_expense(
    start_date: str | None = Query(default=None, description="Inclusive YYYY-MM-DD"),
    end_date: str | None = Query(default=None, description="Inclusive YYYY-MM-DD"),
) -> ExpenseSummary:
    matched = _filter_by_date_range(expenses, start_date, end_date)
    by_category: dict[str, float] = defaultdict(float)
    total = 0.0

    for item in matched:
        total += item.amount
        by_category[item.category.value] += item.amount

    return ExpenseSummary(
        start_date=start_date,
        end_date=end_date,
        count=len(matched),
        total_amount=round(total, 2),
        by_category={cat: round(amt, 2) for cat, amt in by_category.items()},
    )
