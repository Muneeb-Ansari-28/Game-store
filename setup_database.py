import os
import pymysql
import subprocess
from pathlib import Path

# Database connection parameters
DB_HOST = 'localhost'
DB_USER = 'root'
DB_PASSWORD = '280608'
DB_NAME = 'game'

def execute_sql_file(sql_file):
    """Execute SQL commands from a file"""
    print(f"Executing SQL file: {sql_file}")
    
    # First, create the database if it doesn't exist
    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD
    )
    
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
            print(f"Database '{DB_NAME}' created or already exists")
    except Exception as e:
        print(f"Error creating database: {e}")
    finally:
        connection.close()
    
    # Now connect to the database and execute the entire file
    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )
    
    try:
        # Read the SQL file
        with open(sql_file, 'r') as file:
            sql_commands = file.read()
        
        # Execute the SQL commands
        with connection.cursor() as cursor:
            # Split and execute SQL commands individually
            # This is a simple approach and may not work for all SQL files
            # For complex files with stored procedures, triggers, etc.,
            # you might need a more sophisticated parser
            sql_list = sql_commands.split(';')
            
            for sql in sql_list:
                sql = sql.strip()
                if sql:
                    try:
                        cursor.execute(sql)
                        connection.commit()
                    except Exception as e:
                        print(f"Error executing SQL: {sql[:50]}... - {e}")
            
            print("SQL file executed successfully")
            
            # Verify database tables
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            print(f"Tables in the database: {[table[0] for table in tables]}")
            
            # Check if there are games in the table
            cursor.execute("SELECT COUNT(*) FROM Games")
            game_count = cursor.fetchone()[0]
            print(f"Number of games in the database: {game_count}")
    
    except Exception as e:
        print(f"Error executing SQL file: {e}")
    finally:
        connection.close()

def main():
    # Path to the SQL file
    sql_file = Path('game.sql')
    
    if not sql_file.exists():
        print(f"SQL file not found: {sql_file}")
        return
    
    execute_sql_file(sql_file)
    print("\nDatabase setup complete. Now you can run your FastAPI application with 'python main.py'")

if __name__ == "__main__":
    main() 