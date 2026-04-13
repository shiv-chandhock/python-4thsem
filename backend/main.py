# ============================================================
# FILE: main.py
# PURPOSE: Main entry point of the FastAPI backend application
# DESCRIPTION: This is the central file that:
#   1. Creates the FastAPI application instance
#   2. Defines all API endpoints (routes) for the app
#   3. Serves the frontend files to the browser
#
# API ENDPOINTS:
#   POST /api/register   -> Create a new user account
#   POST /api/login      -> Login and get a JWT token
#   GET  /api/expenses   -> Get all expenses of the logged-in user
#   POST /api/expenses   -> Add a new expense
#   DELETE /api/expenses/{id} -> Delete an expense by its ID
#   GET  /               -> Serve the frontend HTML page
#
# HOW TO RUN:
#   python -m uvicorn main:app --reload --port 8000
#   Then open http://localhost:8000 in your browser
# ============================================================

# --- Importing required modules ---
from fastapi import FastAPI, Depends, HTTPException, status  # FastAPI framework and helpers
from fastapi.security import OAuth2PasswordRequestForm       # Built-in form for login (username + password)
from fastapi.middleware.cors import CORSMiddleware            # CORS: allows frontend to talk to backend
from sqlalchemy.orm import Session                           # Database session type
from datetime import timedelta                               # For setting token expiry duration
from fastapi.staticfiles import StaticFiles                  # To serve CSS/JS files
from fastapi.responses import FileResponse                   # To send HTML files as response
import os                                                    # For file path operations

# --- Importing our custom modules ---
import models, schemas, auth                                 # Our database models, schemas, and auth logic
from database import engine, get_db                          # Database engine and session function

# ============================================================
# APP INITIALIZATION
# ============================================================

# --- Create all database tables ---
# This checks our models (User, Expense) and creates the tables
# in expenses.db if they don't already exist.
models.Base.metadata.create_all(bind=engine)

# --- Create the FastAPI app instance ---
app = FastAPI(title="Expense Tracker API")

# --- Configure CORS (Cross-Origin Resource Sharing) ---
# CORS is needed so that the frontend (running in browser) can
# make requests to the backend (running on the server).
# allow_origins=["*"] allows requests from any origin (for development).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],            # Allow all origins (in production, restrict this)
    allow_credentials=True,         # Allow cookies and auth headers
    allow_methods=["*"],            # Allow all HTTP methods (GET, POST, DELETE, etc.)
    allow_headers=["*"],            # Allow all headers
)


# ============================================================
# API ENDPOINT 1: REGISTER A NEW USER
# Route: POST /api/register
# Input: username and password (JSON body)
# Output: the created user object
# ============================================================
@app.post("/api/register", response_model=schemas.User)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Register a new user account."""
    
    # Step 1: Check if username already exists in database
    db_user = auth.get_user(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # Step 2: Hash the password (never store plain text passwords!)
    hashed_password = auth.get_password_hash(user.password)
    
    # Step 3: Create a new User object and save to database
    db_user = models.User(username=user.username, hashed_password=hashed_password)
    db.add(db_user)         # Add to session
    db.commit()             # Save to database
    db.refresh(db_user)     # Refresh to get the auto-generated ID
    
    return db_user           # Return the created user


# ============================================================
# API ENDPOINT 2: LOGIN (Get JWT Token)
# Route: POST /api/login
# Input: username and password (form data)
# Output: JWT access token
# ============================================================
@app.post("/api/login", response_model=schemas.Token)
def login_for_access_token(db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    """Authenticate user and return a JWT token valid for 7 days."""
    
    # Step 1: Find the user and verify their password
    user = auth.get_user(db, username=form_data.username)
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Step 2: Create a JWT token that expires in 7 days
    # The weekly expiry enforces periodic identity confirmation
    access_token_expires = timedelta(days=auth.ACCESS_TOKEN_EXPIRE_DAYS)
    access_token = auth.create_access_token(
        data={"sub": user.username},      # "sub" (subject) = the username
        expires_delta=access_token_expires
    )
    
    # Step 3: Return the token to the user
    return {"access_token": access_token, "token_type": "bearer"}


# ============================================================
# API ENDPOINT 3: GET ALL EXPENSES (Protected - requires login)
# Route: GET /api/expenses
# Output: list of expenses belonging to the logged-in user
# ============================================================
@app.get("/api/expenses", response_model=list[schemas.Expense])
def read_expenses(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Fetch all expenses for the currently logged-in user."""
    
    # Query the database for expenses where owner_id matches the logged-in user
    # skip and limit allow pagination (showing results in chunks)
    expenses = db.query(models.Expense).filter(
        models.Expense.owner_id == current_user.id
    ).offset(skip).limit(limit).all()
    
    return expenses


# ============================================================
# API ENDPOINT 4: ADD A NEW EXPENSE (Protected - requires login)
# Route: POST /api/expenses
# Input: amount, category, description (JSON body)
# Output: the created expense object
# ============================================================
@app.post("/api/expenses", response_model=schemas.Expense)
def create_expense(expense: schemas.ExpenseCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Add a new expense for the currently logged-in user."""
    
    # Step 1: Create an Expense object from the input data
    # model_dump() converts the Pydantic schema to a dictionary
    # owner_id links this expense to the logged-in user
    db_expense = models.Expense(**expense.model_dump(), owner_id=current_user.id)
    
    # Step 2: Save to database
    db.add(db_expense)
    db.commit()
    db.refresh(db_expense)
    
    return db_expense


# ============================================================
# API ENDPOINT 5: DELETE AN EXPENSE (Protected - requires login)
# Route: DELETE /api/expenses/{expense_id}
# Input: expense ID in the URL
# Output: success message
# ============================================================
@app.delete("/api/expenses/{expense_id}")
def delete_expense(expense_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Delete an expense by its ID (only if it belongs to the logged-in user)."""
    
    # Step 1: Find the expense that matches BOTH the expense_id AND the user's id
    # This ensures users can only delete their OWN expenses (security!)
    expense = db.query(models.Expense).filter(
        models.Expense.id == expense_id,
        models.Expense.owner_id == current_user.id
    ).first()
    
    # Step 2: If not found, return a 404 error
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    # Step 3: Delete and save
    db.delete(expense)
    db.commit()
    
    return {"message": "Expense deleted successfully"}


# ============================================================
# SERVING THE FRONTEND
# The backend also serves the frontend HTML, CSS, and JS files.
# This means we only need to run ONE server for everything.
# ============================================================

# --- Serve static files (CSS, images, etc.) from the frontend/src folder ---
app.mount("/src", StaticFiles(directory="../frontend/src"), name="src")

# --- Serve the main HTML page when user visits the root URL "/" ---
@app.get("/")
def read_root():
    """Serve the main frontend page (index.html)."""
    return FileResponse("../frontend/index.html")

# --- Serve any other frontend files (like app.js) ---
@app.get("/{file_path:path}")
def read_static_file(file_path: str):
    """Serve frontend files or fallback to index.html for unknown routes."""
    full_path = os.path.join("../frontend", file_path)
    if os.path.exists(full_path) and os.path.isfile(full_path):
        return FileResponse(full_path)
    return FileResponse("../frontend/index.html")  # Fallback to main page
