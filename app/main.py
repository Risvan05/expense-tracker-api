from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from . import crud, models, schemas
from .database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Expense Tracker API",
    description="A simple REST API to track personal expenses.",
    version="1.0.0",
)

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"


@app.get("/")
def root():
    return {"message": "Expense Tracker API is running. Visit /docs"}


@app.post("/expenses", response_model=schemas.ExpenseOut, status_code=201)
def create_expense(expense: schemas.ExpenseCreate, db: Session = Depends(get_db)):
    return crud.create_expense(db, expense)


@app.get("/expenses", response_model=list[schemas.ExpenseOut])
def list_expenses(
    category: Optional[str] = None,
    month: Optional[str] = Query(None, pattern=MONTH_PATTERN, description="YYYY-MM"),
    skip: int = 0,
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    return crud.get_expenses(db, category, month, skip, limit)


@app.get("/expenses/{expense_id}", response_model=schemas.ExpenseOut)
def read_expense(expense_id: int, db: Session = Depends(get_db)):
    expense = crud.get_expense(db, expense_id)
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expense


@app.put("/expenses/{expense_id}", response_model=schemas.ExpenseOut)
def update_expense(
    expense_id: int, data: schemas.ExpenseCreate, db: Session = Depends(get_db)
):
    expense = crud.update_expense(db, expense_id, data)
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expense


@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, db: Session = Depends(get_db)):
    if not crud.delete_expense(db, expense_id):
        raise HTTPException(status_code=404, detail="Expense not found")


@app.get("/summary", response_model=schemas.Summary)
def monthly_summary(
    month: str = Query(..., pattern=MONTH_PATTERN, description="YYYY-MM"),
    db: Session = Depends(get_db),
):
    return crud.get_summary(db, month)