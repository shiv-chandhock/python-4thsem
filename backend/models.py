# ============================================================
# FILE: models.py
# PURPOSE: Defining database tables using SQLAlchemy ORM
# DESCRIPTION: This file defines the structure of our database
#   tables. We have two tables:
#   1. User  - stores registered users with hashed passwords
#   2. Expense - stores each expense entry linked to a user
# ============================================================

# --- Importing column types from SQLAlchemy ---
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship   # relationship: to link two tables together (like User -> Expenses)
from database import Base                 # Base: the parent class all models inherit from
import datetime                           # datetime: to record the date/time of each expense

# ============================================================
# TABLE 1: User
# This table stores the login credentials of each user.
# Each user has a unique username and a hashed (encrypted) password.
# ============================================================
class User(Base):
    __tablename__ = "users"               # Name of the table in the database

    # Columns:
    id = Column(Integer, primary_key=True, index=True)  # Unique ID for each user (auto-incremented)
    username = Column(String, unique=True, index=True)   # Username must be unique (no duplicates)
    hashed_password = Column(String)                     # We store hashed password, NOT plain text (for security)

    # Relationship: One user can have MANY expenses (One-to-Many relationship)
    # back_populates="owner" links this to the "owner" field in the Expense model
    expenses = relationship("Expense", back_populates="owner")


# ============================================================
# TABLE 2: Expense
# This table stores individual expense records.
# Each expense belongs to one user (linked via owner_id).
# ============================================================
class Expense(Base):
    __tablename__ = "expenses"            # Name of the table in the database

    # Columns:
    id = Column(Integer, primary_key=True, index=True)         # Unique ID for each expense
    amount = Column(Float)                                      # Expense amount (e.g., 250.50)
    category = Column(String)                                   # Category like Food, Housing, etc.
    date = Column(DateTime, default=datetime.datetime.utcnow)   # Auto-filled with current date/time
    description = Column(String, nullable=True)                 # Optional description (can be empty)
    owner_id = Column(Integer, ForeignKey("users.id"))          # Foreign Key linking to the User table

    # Relationship: Each expense belongs to ONE user
    # back_populates="expenses" links this to the "expenses" field in the User model
    owner = relationship("User", back_populates="expenses")
