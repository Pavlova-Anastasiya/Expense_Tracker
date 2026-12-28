from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from expense_tracker.core.deps import get_current_user
from expense_tracker.database import get_db
from expense_tracker.models.expense import Expense
from expense_tracker.models.user import User
from expense_tracker.schemas.expense import (
    CategorySummary,
    ExpenseCreate,
    ExpenseResponse,
    ExpenseSummaryResponse,
    ExpenseUpdate,
)

router = APIRouter(prefix="/expenses", tags=["expenses"])


@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Expense:
    expense = Expense(
        user_id=current_user.id,
        amount=payload.amount,
        category=payload.category,
        description=payload.description,
        spent_at=payload.spent_at,
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense


@router.get("", response_model=list[ExpenseResponse])
def list_expenses(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    category: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Expense]:
    stmt = select(Expense).where(Expense.user_id == current_user.id)

    if category is not None:
        stmt = stmt.where(Expense.category == category.strip().lower())

    stmt = stmt.order_by(Expense.id.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt).all())


@router.get("/summary", response_model=ExpenseSummaryResponse)
def get_expenses_summary(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    date_from: Annotated[datetime | None, Query()] = None,
    date_to: Annotated[datetime | None, Query()] = None,
    category: Annotated[str | None, Query()] = None,
) -> ExpenseSummaryResponse:
    effective_date = func.coalesce(Expense.spent_at, Expense.created_at)
    filters = [Expense.user_id == current_user.id]

    if date_from is not None:
        filters.append(effective_date >= date_from)
    if date_to is not None:
        filters.append(effective_date <= date_to)
    if category is not None:
        filters.append(Expense.category == category.strip().lower())

    rows = db.execute(
        select(
            Expense.category,
            func.coalesce(func.sum(Expense.amount), Decimal("0.00")).label("total_amount"),
            func.count(Expense.id).label("count"),
        )
        .where(*filters)
        .group_by(Expense.category)
        .order_by(func.sum(Expense.amount).desc(), Expense.category.asc())
    ).all()

    by_category = [
        CategorySummary(
            category=str(category_name),
            total_amount=Decimal(str(total_val)),
            count=int(item_count),
        )
        for category_name, total_val, item_count in rows
    ]

    total_amount = sum((item.total_amount for item in by_category), Decimal("0.00"))
    total_count = sum(item.count for item in by_category)

    return ExpenseSummaryResponse(
        total_amount=total_amount,
        count=total_count,
        by_category=by_category,
    )


@router.get("/{expense_id}", response_model=ExpenseResponse)
def get_expense(
    expense_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Expense:
    expense = db.scalar(
        select(Expense).where(
            Expense.id == expense_id,
            Expense.user_id == current_user.id,
        )
    )
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Расход не найден",
        )
    return expense


@router.patch("/{expense_id}", response_model=ExpenseResponse)
def update_expense(
    expense_id: int,
    payload: ExpenseUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Expense:
    expense = db.scalar(
        select(Expense).where(
            Expense.id == expense_id,
            Expense.user_id == current_user.id,
        )
    )
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Расход не найден",
        )

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(expense, field, value)

    db.commit()
    db.refresh(expense)
    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    expense = db.scalar(
        select(Expense).where(
            Expense.id == expense_id,
            Expense.user_id == current_user.id,
        )
    )
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Расход не найден",
        )

    db.delete(expense)
    db.commit()
