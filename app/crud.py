import datetime
from sqlalchemy import func
from sqlalchemy.orm import Session
from . import models, schemas


def month_range(month: str):
    """'2026-12' -> (2026-12-01, 2027-01-01)"""
    start = datetime.datetime.strptime(month, "%Y-%m").date()
    if start.month == 12:
        end = datetime.date(start.year + 1, 1, 1)
    else:
        end = datetime.date(start.year, start.month + 1, 1)
    return start, end


def create_expense(db: Session, expense: schemas.ExpenseCreate):
    db_expense = models.Expense(**expense.model_dump())
    db.add(db_expense)
    db.commit()
    db.refresh(db_expense)
    return db_expense


def get_expense(db: Session, expense_id: int):
    return db.query(models.Expense).filter(models.Expense.id == expense_id).first()


def get_expenses(db: Session, category=None, month=None, skip=0, limit=100):
    query = db.query(models.Expense)
    if category:
        query = query.filter(models.Expense.category == category)
    if month:
        start, end = month_range(month)
        query = query.filter(models.Expense.date >= start, models.Expense.date < end)
    return query.order_by(models.Expense.date.desc()).offset(skip).limit(limit).all()


def update_expense(db: Session, expense_id: int, data: schemas.ExpenseCreate):
    db_expense = get_expense(db, expense_id)
    if not db_expense:
        return None
    for key, value in data.model_dump().items():
        setattr(db_expense, key, value)
    db.commit()
    db.refresh(db_expense)
    return db_expense


def delete_expense(db: Session, expense_id: int):
    db_expense = get_expense(db, expense_id)
    if not db_expense:
        return False
    db.delete(db_expense)
    db.commit()
    return True


def get_summary(db: Session, month: str):
    start, end = month_range(month)
    rows = (
        db.query(models.Expense.category, func.sum(models.Expense.amount))
        .filter(models.Expense.date >= start, models.Expense.date < end)
        .group_by(models.Expense.category)
        .all()
    )
    by_category = [{"category": c, "total": round(t, 2)} for c, t in rows]
    total = round(sum(item["total"] for item in by_category), 2)
    return {"month": month, "total": total, "by_category": by_category}