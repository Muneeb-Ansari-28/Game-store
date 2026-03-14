import os
import sys
import pymysql
import subprocess
from pathlib import Path

def check_database_connection():
    """Check if the database exists and is accessible"""
    try:
        connection = pymysql.connect(
            host='localhost',
            user='root',
            password='280608',
            database='game'
        )
        
        with connection.cursor() as cursor:
            # Check if the Games table exists
            cursor.execute("SELECT COUNT(*) FROM Games")
            count = cursor.fetchone()[0]
            print(f"Database connection successful. Found {count} games.")
        
        connection.close()
        return True
    
    except Exception as e:
        print(f"Database connection error: {e}")
        return False

def setup_database():
    """Set up the database if it's not already set up"""
    # Check if setup_database.py exists
    setup_script = Path('setup_database.py')
    if not setup_script.exists():
        print("Database setup script not found. Please make sure setup_database.py is in the current directory.")
        return False
    
    print("Setting up the database...")
    result = subprocess.run([sys.executable, 'setup_database.py'], capture_output=True, text=True)
    
    if result.returncode != 0:
        print("Error setting up the database:")
        print(result.stderr)
        return False
    
    print(result.stdout)
    return True

def run_application():
    """Run the FastAPI application"""
    print("\nStarting the Game Store application...")
    print("Access the website at http://localhost:8000")
    print("Press Ctrl+C to stop the server")
    
    # Run the FastAPI application
    os.system(f"{sys.executable} main.py")

def main():
    print("Game Store Application Setup")
    print("===========================")
    
    # Check if database is already set up
    if not check_database_connection():
        print("\nDatabase not accessible. Setting up database...")
        if not setup_database():
            print("Failed to set up the database. Please check the errors above.")
            return
    
    # Run the application
    run_application()

if __name__ == "__main__":
    main() 