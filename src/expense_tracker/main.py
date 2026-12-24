from fastapi import FastAPI

from expense_tracker.routers.auth import router as auth_router

app = FastAPI(title="Expense Tracker")
app.include_router(auth_router)