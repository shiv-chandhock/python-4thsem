# ============================================================
# FILE: database.py
# PURPOSE: Database connection setup using SQLAlchemy ORM
# DESCRIPTION: This file is responsible for creating the
#   connection to our SQLite database and providing a
#   reusable database session for all other parts of the app.
# ============================================================

# --- Importing required modules from SQLAlchemy ---
from sqlalchemy import create_engine                    # create_engine: creates the connection to the database
from sqlalchemy.ext.declarative import declarative_base # declarative_base: base class for our database models (tables)
from sqlalchemy.orm import sessionmaker                 # sessionmaker: creates database sessions (like opening a notebook to read/write)

# --- Database URL ---
# We are using SQLite (a lightweight file-based database).
# The database file "expenses.db" will be created in the backend folder.
# For bigger projects, we can switch to MySQL or PostgreSQL by changing this URL.
SQLALCHEMY_DATABASE_URL = "sqlite:///./expenses.db"

# --- Creating the Database Engine ---
# The engine is the starting point for any SQLAlchemy application.
# "check_same_thread=False" is needed for SQLite to allow multiple requests.
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# --- Creating a Session Factory ---
# A session is like a conversation with the database.
# autocommit=False  -> we manually control when to save changes
# autoflush=False   -> we manually control when to send data to the DB
# bind=engine       -> connect this session to our database engine
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# --- Base class for our models ---
# All our database table classes (User, Expense) will inherit from this Base.
Base = declarative_base()

# --- Dependency function to get a database session ---
# This function is used by FastAPI's "Depends" system.
# It opens a new database session for each API request,
# and automatically closes it when the request is done.
# This prevents database connection leaks.
def get_db():
    db = SessionLocal()        # Step 1: Open a new session
    try:
        yield db               # Step 2: Give the session to the API endpoint
    finally:
        db.close()             # Step 3: Close the session after the request is finished
