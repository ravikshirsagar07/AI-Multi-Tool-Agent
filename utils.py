import os
import time
import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import pandas as pd
from config import DEFAULT_DB_PATH, LOG_FILE_PATH, BASE_DIR

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE_PATH, encoding="utf-8")
    ]
)
logger = logging.getLogger("MultiToolAgent")

def seed_database(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Seeds the SQLite database with dummy employee records if it doesn't exist."""
    if db_path.exists() and db_path.stat().st_size > 0:
        logger.info(f"Database already exists at {db_path}. Skipping seeding.")
        return

    logger.info(f"Seeding database at {db_path}...")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Create employees table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            role TEXT NOT NULL,
            salary REAL NOT NULL,
            hire_date TEXT NOT NULL,
            performance_rating REAL
        )
    """)
    
    # Mock data
    mock_employees = [
        ("Aarav Sharma", "Engineering", "Senior Developer", 95000.0, "2021-03-15", 4.7),
        ("Aditi Rao", "Marketing", "Marketing Manager", 75000.0, "2020-08-10", 4.2),
        ("Rohan Verma", "Engineering", "QA Engineer", 60000.0, "2022-01-10", 4.0),
        ("Priya Patel", "HR", "HR Director", 110000.0, "2018-05-20", 4.9),
        ("Vikram Singh", "Sales", "Sales Executive", 55000.0, "2023-02-01", 3.8),
        ("Ananya Iyer", "Finance", "Financial Analyst", 80000.0, "2021-11-15", 4.5),
        ("Kabir Mehta", "Engineering", "DevOps Engineer", 88000.0, "2022-07-19", 4.3),
        ("Neha Gupta", "Sales", "Sales Manager", 85000.0, "2019-10-05", 4.6),
        ("Siddharth Joshi", "Product", "Product Manager", 105000.0, "2020-02-14", 4.8),
        ("Meera Nair", "HR", "HR Assistant", 48000.0, "2023-06-01", 4.1),
        ("Rahul Deshmukh", "Engineering", "Junior Developer", 52000.0, "2023-09-10", 3.9),
        ("Sneha Kulkarni", "Marketing", "SEO Specialist", 58000.0, "2022-04-12", 4.0),
    ]
    
    cursor.executemany("""
        INSERT INTO employees (name, department, role, salary, hire_date, performance_rating)
        VALUES (?, ?, ?, ?, ?, ?)
    """, mock_employees)
    
    conn.commit()
    conn.close()
    logger.info("Database successfully seeded.")

def log_agent_interaction(
    query: str,
    tool_name: Optional[str],
    execution_time_ms: float,
    tokens_used: int,
    error: Optional[str] = None
) -> None:
    """Logs details of an agent interaction including execution time, tools, and token details."""
    log_msg = (
        f"Query: {query} | "
        f"Tool Used: {tool_name or 'None'} | "
        f"Execution Time: {execution_time_ms:.2f}ms | "
        f"Tokens: {tokens_used}"
    )
    if error:
        log_msg += f" | Error: {error}"
        logger.error(log_msg)
    else:
        logger.info(log_msg)

class Timer:
    """Utility class to measure execution time of blocks."""
    def __enter__(self):
        self.start = time.perf_counter()
        return self
        
    @property
    def interval(self) -> float:
        end = getattr(self, 'end', time.perf_counter())
        return (end - self.start) * 1000  # in ms
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end = time.perf_counter()
