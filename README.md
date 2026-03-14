# Game Store Web Application

A responsive e-commerce website built with FastAPI and MySQL for selling video games.

## Prerequisites

- Python 3.7 or higher
- MySQL Server
- The required Python packages (installed with pip)

## Database Setup

The application uses MySQL as its database. The database configuration is:

- Host: localhost
- User: root
- Password: 280608 
- Database name: game

The SQL schema file `game.sql` is provided and contains all the necessary tables, views, and sample data.

## Installation

1. Clone or download this repository
2. Install the required dependencies:

```bash
pip install -r requirements.txt
```

3. Run the database setup script:

```bash
python setup_database.py
```

This script will:
- Create the database if it doesn't exist
- Create all the necessary tables
- Add sample data

## Running the Application

You can start the application with:

```bash
python run_app.py
```

Or manually with:

```bash
python main.py
```

The application will be available at http://localhost:8000

## Features

- Responsive design with Bootstrap
- User authentication (register/login)
- Game catalog browsing
- Shopping cart functionality
- Checkout process
- Database integration

## Project Structure

- `main.py` - The FastAPI application
- `templates/` - HTML templates for the website
- `static/` - Static files (CSS, JavaScript)
- `setup_database.py` - Database setup script
- `run_app.py` - Utility script to run the application
- `game.sql` - SQL schema and sample data

## API Endpoints

### Authentication
- POST `/login` - User login
- GET `/logout` - User logout
- POST `/register` - User registration

### Pages
- GET `/` - Home page
- GET `/login` - Login page
- GET `/register` - Registration page
- GET `/cart` - Shopping cart page

### API
- GET `/api/games` - List all games
- GET `/api/games/{game_id}` - Get game details
- POST `/api/checkout` - Process checkout
- GET `/api/user/status` - Get current user status 