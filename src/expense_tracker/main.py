from fastapi import FastAPI

from expense_tracker.routers.auth import router as auth_router
from expense_tracker.routers.expenses import router as expenses_router

app = FastAPI(title="Expense Tracker")
app.include_router(auth_router)
app.include_router(expenses_router)
