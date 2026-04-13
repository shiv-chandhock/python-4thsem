# ============================================================
# FILE: schemas.py
# PURPOSE: Data validation schemas using Pydantic
# DESCRIPTION: Schemas define the shape of data that the API
#   accepts (input) and returns (output). Pydantic automatically
#   validates the data — if someone sends wrong data, it will
#   reject it with a clear error message.
#
# KEY CONCEPT: Schemas vs Models
#   - models.py  = defines DATABASE tables (how data is stored)
#   - schemas.py = defines API data shapes (how data is sent/received)
# ============================================================

from pydantic import BaseModel            # BaseModel: parent class for all schemas
from typing import List, Optional         # List: for arrays, Optional: for fields that can be empty
from datetime import datetime             # datetime: for date fields


# ============================================================
# EXPENSE SCHEMAS
# ============================================================

# --- Base schema: common fields shared by create and response ---
class ExpenseBase(BaseModel):
    amount: float                         # Expense amount (must be a number)
    category: str                         # Category name (must be a string)
    description: Optional[str] = None     # Optional description (defaults to None if not provided)

# --- Schema for CREATING a new expense (input from user) ---
# Inherits all fields from ExpenseBase, no extra fields needed
class ExpenseCreate(ExpenseBase):
    pass

# --- Schema for RETURNING expense data (output to user) ---
# Includes extra fields that the database generates automatically
class Expense(ExpenseBase):
    id: int                               # Database-generated unique ID
    owner_id: int                         # ID of the user who owns this expense
    date: datetime                        # Auto-generated date/time of the expense

    class Config:
        from_attributes = True            # Tells Pydantic to read data from SQLAlchemy model objects


# ============================================================
# USER SCHEMAS
# ============================================================

# --- Base schema: only the username ---
class UserBase(BaseModel):
    username: str                         # Username (must be a string)

# --- Schema for CREATING/REGISTERING a new user (input) ---
# Includes the password field (only used during registration)
class UserCreate(UserBase):
    password: str                         # Plain text password (will be hashed before storing)

# --- Schema for RETURNING user data (output) ---
# NOTE: We NEVER return the password back to the user (security!)
class User(UserBase):
    id: int                               # Database-generated user ID
    expenses: List[Expense] = []          # List of all expenses belonging to this user

    class Config:
        from_attributes = True            # Tells Pydantic to read data from SQLAlchemy model objects


# ============================================================
# TOKEN SCHEMAS (for JWT Authentication)
# ============================================================

# --- Schema for the JWT token response after login ---
class Token(BaseModel):
    access_token: str                     # The JWT token string
    token_type: str                       # Token type (always "bearer")

# --- Schema for data stored inside the JWT token ---
class TokenData(BaseModel):
    username: Optional[str] = None        # Username extracted from the token
