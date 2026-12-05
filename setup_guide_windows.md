# Windows 11 & VS Code Development Setup Guide

This guide walks through configuring, developing, and running **FlashFS** on Windows 11 using Visual Studio Code and Python.

---

## 1. System Requirements

- **Operating System:** Windows 11 (or Windows 10 Build 19041+)
- **Python:** Python 3.10 to 3.13 (64-bit)
- **Editor:** Visual Studio Code with the Python extension
- **Database:** PostgreSQL 14+ (or automatic SQLite fallback built-in)

---

## 2. Step-by-Step Installation

### Step 1: Open Project in VS Code
1. Launch **Visual Studio Code**.
2. Click **File > Open Folder...** and select `C:\Users\acer\Downloads\project 5`.
3. Open the integrated terminal (`Ctrl + \`` or **Terminal > New Terminal**).

### Step 2: Initialize Virtual Environment
Run the following in PowerShell:

```powershell
# Create isolated virtual environment
python -m venv .venv

# If script execution is restricted on Windows, allow current process execution:
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# Activate the environment
.\.venv\Scripts\Activate.ps1
```

*(You will see `(.venv)` appear at the beginning of your terminal prompt).*

### Step 3: Install Required Dependencies
```powershell
pip install -r requirements.txt
```

This installs:
- `flask` (REST framework and web server)
- `psycopg[binary]` (PostgreSQL Psycopg 3 driver with precompiled C extensions)
- `python-dotenv` (Configuration loader)
- `pytest` (Test harness)

### Step 4: Environment Variables Setup
Copy the example configuration file:
```powershell
Copy-Item .env.example .env
```
Edit `.env` to configure your PostgreSQL credentials. If you do not have PostgreSQL installed, keep `USE_SQLITE_FALLBACK=True` to run with full functionality via SQLite.

### Step 5: (Optional) PostgreSQL Setup
If using PostgreSQL:
1. Ensure the PostgreSQL service is running:
   ```powershell
   Get-Service -Name postgresql*
   ```
2. Create the target database using `psql` or pgAdmin:
   ```sql
   CREATE DATABASE flashfs;
   ```
3. Update `.env` with your username and password.

---

## 3. Running the Application

Launch the Flask development server:
```powershell
python app.py
```

Output:
```
[*] Starting FlashFS on http://127.0.0.1:5000
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

Open your browser to: **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 4. Running Automated Tests

Run all unit and integration tests:
```powershell
pytest -v
```

To run a specific test suite:
```powershell
pytest tests/test_records_and_engine.py -v
pytest tests/test_segments_and_cleaner.py -v
pytest tests/test_workloads.py -v
pytest tests/test_recovery.py -v
```
