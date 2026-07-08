import os
import re
import sys
import math
import sqlite3
import subprocess
import pandas as pd
import pypdf
import wikipedia
from pathlib import Path
from typing import Dict, Any, Optional
from duckduckgo_search import DDGS
from config import DEFAULT_DB_PATH, UPLOADS_DIR, BASE_DIR
import logging

logger = logging.getLogger("MultiToolAgent")

def calculator_tool(expression: str) -> str:
    """Safely evaluates basic mathematical and arithmetic expressions.
    
    Supports basic arithmetic (+, -, *, /, **), percentages, square roots (sqrt),
    powers (pow), trigonometry (sin, cos, tan), logarithmic functions (log, log10),
    and absolute values (abs).
    """
    logger.info(f"Calculator Tool invoked with expression: {expression}")
    # Replace common formatting
    expr = expression.replace('^', '**').replace('x', '*').replace('X', '*')
    
    # Allowed functions
    allowed_names = {
        'sqrt': math.sqrt,
        'pow': math.pow,
        'pi': math.pi,
        'e': math.e,
        'log': math.log,
        'log10': math.log10,
        'sin': math.sin,
        'cos': math.cos,
        'tan': math.tan,
        'abs': abs,
    }
    
    # Whitelist verification: check if characters are safe
    test_expr = expr.lower()
    for name in allowed_names.keys():
        test_expr = test_expr.replace(name, '')
    
    # Remove numbers, mathematical symbols, spaces
    cleaned_test = re.sub(r'[0-9+\-*/().\s%]', '', test_expr)
    
    if cleaned_test != '':
        return f"Error: Expression contains forbidden characters or functions: '{cleaned_test}'"
        
    try:
        # Evaluate in restricted scope
        result = eval(expr, {"__builtins__": None}, allowed_names)
        return str(result)
    except Exception as e:
        return f"Error evaluating expression: {str(e)}"

def duckduckgo_search_tool(query: str) -> str:
    """Searches the web for up-to-date information on current events, people, places, etc."""
    logger.info(f"DuckDuckGo Search Tool invoked with query: {query}")
    
    # 1. Clean query: replace unicode symbols like ₹ that might break search parsing
    clean_query = query.replace("₹", "Rs. ").replace("INR", "Rs. ")
    
    # 2. Rate-limiting protection: add a delay to prevent DDG block/rate-limits
    import time
    time.sleep(1.5)
    
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(clean_query, max_results=3))
            
            # 3. Fallback: If no results found, retry by simplifying the query
            if not results:
                words = clean_query.split()
                if len(words) > 4:
                    broad_query = " ".join(words[:4])
                    logger.info(f"No results for specific query. Retrying broad search: {broad_query}")
                    time.sleep(1.0)
                    results = list(ddgs.text(broad_query, max_results=3))
                    
            if not results:
                return "No search results found. (Please try a simpler search query)"
            
            formatted = []
            for r in results:
                formatted.append(f"Title: {r.get('title')}\nURL: {r.get('href')}\nSnippet: {r.get('body')}\n")
            return "\n".join(formatted)
    except Exception as e:
        return f"Search error: {str(e)}"

def wikipedia_tool(query: str) -> str:
    """Searches Wikipedia for summary articles and general information about topics."""
    logger.info(f"Wikipedia Tool invoked with query: {query}")
    try:
        wikipedia.set_lang("en")
        search_results = wikipedia.search(query, results=3)
        if not search_results:
            return "No Wikipedia page found matching the query."
            
        summary = wikipedia.summary(search_results[0], sentences=3, auto_suggest=False)
        return f"Page: {search_results[0]}\nSummary: {summary}\nLink: https://en.wikipedia.org/wiki/{search_results[0].replace(' ', '_')}"
    except Exception as e:
        return f"Wikipedia error: {str(e)}"

def pdf_reader_tool(query: str) -> str:
    """Extracts text from the uploaded PDF and searches for sections relevant to the query.
    Use this to summarize, outline, or answer questions about the PDF document.
    """
    logger.info(f"PDF Reader Tool invoked with query: {query}")
    pdf_files = list(UPLOADS_DIR.glob("*.pdf"))
    if not pdf_files:
        return "No PDF files found in the uploads folder. Please upload a PDF file in the sidebar first."
        
    # Get the latest uploaded PDF
    pdf_path = max(pdf_files, key=lambda f: f.stat().st_mtime)
    
    try:
        reader = pypdf.PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
                
        if not text.strip():
            return f"The uploaded PDF '{pdf_path.name}' appears to have no extractable text."
            
        query_lower = query.lower()
        # If user asks to summarize the file
        if any(w in query_lower for w in ["summarize", "summary", "overview", "describe", "about"]):
            return (
                f"Document Name: {pdf_path.name}\n"
                f"Total Pages: {len(reader.pages)}\n"
                f"Total Length: {len(text)} characters\n\n"
                f"Content Preview (First 3000 characters):\n"
                f"----------------------------------------\n"
                f"{text[:3000]}..."
            )
            
        # Semantic chunk search
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
            
        keywords = [w.lower() for w in query.split() if len(w) > 3]
        if not keywords:
            return f"Document Name: {pdf_path.name}\nPreview of content:\n{text[:2000]}..."
            
        scored = []
        for p in paragraphs:
            score = sum(1 for w in keywords if w in p.lower())
            if score > 0:
                scored.append((score, p))
                
        scored.sort(reverse=True, key=lambda x: x[0])
        top_chunks = [p for _, p in scored[:4]]
        
        if not top_chunks:
            return f"Document Name: {pdf_path.name}\nNo specific matches found. Here is a preview of the content:\n{text[:2000]}..."
            
        return f"Document Name: {pdf_path.name}\nRelevant sections found:\n\n" + "\n\n---\n\n".join(top_chunks)
        
    except Exception as e:
        return f"Error reading PDF: {str(e)}"

def csv_analyzer_tool(query: str) -> str:
    """Inspects and describes structural metadata, statistics, and records in the uploaded CSV.
    Use this to identify columns, check missing values, or view raw rows of the dataset.
    """
    logger.info(f"CSV Analyzer Tool invoked with query: {query}")
    csv_files = list(UPLOADS_DIR.glob("*.csv"))
    if not csv_files:
        return "No CSV files found in the uploads folder. Please upload a CSV file in the sidebar first."
        
    csv_path = max(csv_files, key=lambda f: f.stat().st_mtime)
    
    try:
        df = pd.read_csv(csv_path)
        q_lower = query.lower()
        
        if any(w in q_lower for w in ["column", "schema", "header", "features", "type"]):
            cols = list(df.columns)
            dtypes = {c: str(t) for c, t in zip(df.columns, df.dtypes)}
            col_list = [f"- {c} ({dtypes[c]})" for c in cols]
            return f"CSV Name: {csv_path.name}\nColumns:\n" + "\n".join(col_list)
            
        if any(w in q_lower for w in ["missing", "null", "empty", "nan"]):
            missing = df.isnull().sum()
            pct = (df.isnull().sum() / len(df)) * 100
            report = [f"- {c}: {missing[c]} ({pct[c]:.1f}%)" for c in df.columns]
            return f"CSV Name: {csv_path.name}\nMissing values report:\n" + "\n".join(report)
            
        if any(w in q_lower for w in ["describe", "stats", "summary", "statistics"]):
            desc = df.describe(include='all').fillna("N/A").to_markdown()
            return f"CSV Name: {csv_path.name}\nSummary Statistics:\n{desc}"
            
        if any(w in q_lower for w in ["average", "mean", "min", "max", "sum"]):
            num_df = df.select_dtypes(include=['number'])
            if num_df.empty:
                return f"CSV Name: {csv_path.name}\nNo numeric columns are available to compute averages or stats."
            means = num_df.mean()
            mins = num_df.min()
            maxs = num_df.max()
            lines = [f"- {c}: Mean={means[c]:.2f}, Min={mins[c]:.2f}, Max={maxs[c]:.2f}" for c in num_df.columns]
            return f"CSV Name: {csv_path.name}\nSummary statistics for numeric columns:\n" + "\n".join(lines)
            
        # Default: Return general info and first few rows
        shape = df.shape
        head = df.head(5).fillna("N/A").to_markdown(index=False)
        return (
            f"CSV Name: {csv_path.name}\n"
            f"Shape: {shape[0]} rows, {shape[1]} columns\n"
            f"Columns: {', '.join(df.columns)}\n\n"
            f"Preview (First 5 rows):\n{head}"
        )
    except Exception as e:
        return f"Error analyzing CSV: {str(e)}"

def sqlite_database_tool(query: str) -> str:
    """Executes a SQL query on the SQLite database and returns the result table.
    
    If no custom database is uploaded, it runs on the seeded `employees.db`.
    Use 'schema' or 'show tables' first to see tables and columns.
    """
    logger.info(f"SQLite Tool invoked with query: {query}")
    db_files = list(UPLOADS_DIR.glob("*.db")) + list(UPLOADS_DIR.glob("*.sqlite"))
    if db_files:
        db_path = max(db_files, key=lambda f: f.stat().st_mtime)
    else:
        db_path = DEFAULT_DB_PATH
        
    if not db_path.exists():
        return "Database file not found. Seeding error or no database uploaded."
        
    conn = None
    try:
        conn = sqlite3.connect(str(db_path))
        
        # Check if the model is asking for database metadata
        q_clean = query.strip().lower()
        if q_clean == "schema" or "show tables" in q_clean or "list tables" in q_clean:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            if not tables:
                return f"Connected to database '{db_path.name}' but found no tables."
            
            schema_out = []
            for t in tables:
                t_name = t[0]
                cursor.execute(f"PRAGMA table_info({t_name});")
                cols = cursor.fetchall()
                col_desc = ", ".join([f"{c[1]} ({c[2]})" for c in cols])
                schema_out.append(f"Table '{t_name}': {col_desc}")
            return f"Database: {db_path.name}\nSchema:\n" + "\n".join(schema_out)
            
        # Otherwise execute the SQL query directly
        df = pd.read_sql_query(query, conn)
        if df.empty:
            return f"Query executed successfully, but returned 0 rows. (Database: {db_path.name})"
            
        # Return as Markdown table
        return f"Database: {db_path.name}\n\nResults:\n{df.to_markdown(index=False)}"
        
    except Exception as e:
        return f"SQL Error on database '{db_path.name}': {str(e)}"
    finally:
        if conn:
            conn.close()

def python_code_tool(code: str) -> str:
    """Executes a Python code block in a local subprocess and captures its text outputs.
    
    If the code creates plots, save them to 'uploads/plot.png' (e.g., using `plt.savefig('uploads/plot.png')`).
    Always use non-blocking plotting (e.g., `import matplotlib; matplotlib.use('Agg')`).
    """
    logger.info(f"Python Code Tool invoked with code:\n{code}")
    
    # Strip markdown code blocks
    code_clean = code.strip()
    if code_clean.startswith("```python"):
        code_clean = code_clean[9:]
    if code_clean.startswith("```"):
        code_clean = code_clean[3:]
    if code_clean.endswith("```"):
        code_clean = code_clean[:-3]
    code_clean = code_clean.strip()
    
    # Force Agg backend to prevent Tkinter popups on windows
    backend_inject = "import matplotlib\nmatplotlib.use('Agg')\n"
    full_code = backend_inject + code_clean
    
    # Ensure uploads directory is configured correctly
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    script_path = UPLOADS_DIR / "temp_script.py"
    
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(full_code)
        
    # Locate current python executable
    python_exe = sys.executable
    
    try:
        # Run script with 30s timeout
        res = subprocess.run(
            [python_exe, str(script_path)],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(BASE_DIR)
        )
        
        # Clean up script file
        if script_path.exists():
            script_path.unlink()
            
        out = ""
        if res.stdout:
            out += f"Stdout:\n{res.stdout}\n"
        if res.stderr:
            out += f"Stderr:\n{res.stderr}\n"
            
        # Check if plot was output
        plot_path = UPLOADS_DIR / "plot.png"
        if plot_path.exists():
            out += f"\n[PLOT_GENERATED] plot.png"
            
        if not out.strip():
            out = "Execution succeeded with no text output."
            
        return out
        
    except subprocess.TimeoutExpired:
        if script_path.exists():
            script_path.unlink()
        return "Error: Execution timed out (limit: 30 seconds)."
    except Exception as e:
        if script_path.exists():
            script_path.unlink()
        return f"Error executing code: {str(e)}"
