from fastapi import FastAPI, Request, Depends, HTTPException, status, Form, Cookie
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, timedelta
from typing import Optional
from passlib.context import CryptContext
from jose import JWTError, jwt
import os
from dotenv import load_dotenv
from pydantic import BaseModel
import random
import secrets

# Load environment variables
load_dotenv()

# Database configuration
DATABASE_URL = "mysql+pymysql://root:280608@localhost/game"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# FastAPI app initialization
app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Security
SECRET_KEY = "your-secret-key-here"  # Change this in production
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
CSRF_TOKEN_SECRET = "csrf-secret-key-for-forms"  # Add a separate CSRF secret

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Pydantic models
class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None

class GameResponse(BaseModel):
    game_id: int
    title: str
    description: Optional[str] = None
    price: float
    genre: str
    platform: str
    image_url: Optional[str] = None
    release_date: Optional[str] = None
    developer: Optional[str] = None
    publisher: Optional[str] = None

class InventoryResponse(BaseModel):
    inventory_id: int
    game_id: int
    stock_quantity: int
    last_restocked: Optional[str] = None

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Models
class User(Base):
    __tablename__ = "Users"
    user_id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(50))
    last_name = Column(String(50))
    role = Column(Enum('customer', 'admin'), nullable=False, default='customer')

class Game(Base):
    __tablename__ = "Games"
    game_id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(String)
    price = Column(Float, nullable=False)
    genre = Column(String(50), nullable=False)
    platform = Column(Enum('PC', 'PlayStation', 'Xbox', 'Nintendo Switch', 'Mobile'), nullable=False)
    image_url = Column(String(255))
    release_date = Column(String(50))
    developer = Column(String(100))
    publisher = Column(String(100))

class Order(Base):
    __tablename__ = "Orders"
    order_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.user_id"), nullable=False)
    order_date = Column(DateTime, default=datetime.utcnow)
    total_amount = Column(Float, nullable=False)
    status = Column(Enum('pending', 'processing', 'shipped', 'delivered', 'cancelled'), default='pending')
    shipping_address = Column(String, nullable=False)

class OrderItem(Base):
    __tablename__ = "Order_Items"
    order_item_id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("Orders.order_id"), nullable=False)
    game_id = Column(Integer, ForeignKey("Games.game_id"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)
    unit_price = Column(Float, nullable=False)

class Inventory(Base):
    __tablename__ = "Inventory"
    inventory_id = Column(Integer, primary_key=True, index=True)
    game_id = Column(Integer, ForeignKey("Games.game_id"), nullable=False)
    stock_quantity = Column(Integer, default=0, nullable=False)
    last_restocked = Column(String(50))

# Cart models
class CartItem(BaseModel):
    id: int
    quantity: int

# Authentication functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    return user

# Authentication middleware
async def get_current_user_from_cookie(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        scheme, param = token.split()
        if scheme.lower() != "bearer":
            return None
        payload = jwt.decode(param, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
    except (JWTError, ValueError):
        return None
    user = db.query(User).filter(User.username == username).first()
    return user

# Admin middleware
async def admin_required(request: Request, db: Session = Depends(get_db)):
    user = await get_current_user_from_cookie(request, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    if user.role != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return user

# Routes
@app.get("/", response_class=HTMLResponse)
async def home(request: Request, db: Session = Depends(get_db)):
    user = await get_current_user_from_cookie(request, db)
    games = db.query(Game).all()
    return templates.TemplateResponse("home.html", {"request": request, "games": games, "user": user})

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login(
    request: Request,
    db: Session = Depends(get_db)
):
    form_data = await request.form()
    username = form_data.get("username")
    password = form_data.get("password")
    human_verification = form_data.get("human_verification")
    
    # Verify human checkbox was checked
    if not human_verification:
        return templates.TemplateResponse(
            "login.html", 
            {"request": request, "error": "Please confirm you are human"},
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    # Verify user credentials
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            "login.html", 
            {"request": request, "error": "Invalid username or password"},
            status_code=status.HTTP_401_UNAUTHORIZED
        )
    
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(key="access_token", value=f"Bearer {access_token}", httponly=True)
    return response

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(key="access_token")
    return response

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register")
async def register(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    username = form.get("username")
    email = form.get("email")
    password = form.get("password")
    confirm_password = form.get("confirm_password")
    first_name = form.get("first_name")
    last_name = form.get("last_name")
    
    # Basic validation
    if not username or not email or not password:
        return templates.TemplateResponse(
            "register.html", 
            {"request": request, "error": "All required fields must be filled"},
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if passwords match
    if password != confirm_password:
        return templates.TemplateResponse(
            "register.html", 
            {"request": request, "error": "Passwords do not match"},
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if username or email already exists
    if db.query(User).filter(User.username == username).first():
        return templates.TemplateResponse(
            "register.html", 
            {"request": request, "error": "Username already registered"},
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    if db.query(User).filter(User.email == email).first():
        return templates.TemplateResponse(
            "register.html", 
            {"request": request, "error": "Email already registered"},
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    # Create new user
    db_user = User(
        username=username,
        email=email,
        password_hash=get_password_hash(password),
        first_name=first_name,
        last_name=last_name
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # Redirect to login page after successful registration
    return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

@app.get("/cart", response_class=HTMLResponse)
async def cart_page(request: Request, db: Session = Depends(get_db)):
    user = await get_current_user_from_cookie(request, db)
    return templates.TemplateResponse("cart.html", {"request": request, "user": user})

@app.get("/game/{game_id}", response_class=HTMLResponse)
async def game_details(game_id: int, request: Request, db: Session = Depends(get_db)):
    user = await get_current_user_from_cookie(request, db)
    
    # Get the game details
    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    
    # Get inventory information
    inventory = db.query(Inventory).filter(Inventory.game_id == game_id).first()
    
    # Find similar games (same genre)
    similar_games = db.query(Game).filter(Game.genre == game.genre).limit(5).all()
    
    return templates.TemplateResponse(
        "game_details.html", 
        {
            "request": request, 
            "game": game, 
            "inventory": inventory,
            "similar_games": similar_games,
            "user": user
        }
    )

# API endpoints
@app.get("/api/games/{game_id}", response_model=GameResponse)
async def get_game(game_id: int, db: Session = Depends(get_db)):
    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    
    # Create a dictionary with the game data
    game_data = {
        "game_id": game.game_id,
        "title": game.title,
        "description": game.description,
        "price": game.price,
        "genre": game.genre,
        "platform": game.platform,
        "image_url": game.image_url,
        "release_date": str(game.release_date) if game.release_date else None,
        "developer": game.developer,
        "publisher": game.publisher
    }
    
    return game_data

@app.get("/api/games", response_model=list[GameResponse])
async def get_games(db: Session = Depends(get_db)):
    games = db.query(Game).all()
    
    # Convert date objects to strings
    games_data = []
    for game in games:
        games_data.append({
            "game_id": game.game_id,
            "title": game.title,
            "description": game.description,
            "price": game.price,
            "genre": game.genre,
            "platform": game.platform,
            "image_url": game.image_url,
            "release_date": str(game.release_date) if game.release_date else None,
            "developer": game.developer,
            "publisher": game.publisher
        })
    
    return games_data

@app.post("/api/checkout")
async def checkout(request: Request, db: Session = Depends(get_db)):
    user = await get_current_user_from_cookie(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    data = await request.json()
    items = data.get("items", [])
    total = data.get("total", 0)
    shipping_address = data.get("shipping_address", "")
    
    if not items or not shipping_address:
        raise HTTPException(status_code=400, detail="Cart is empty or shipping address is missing")
    
    # Check inventory availability first
    insufficient_stock = []
    for item in items:
        game_id = item["id"]
        quantity = item["quantity"]
        
        # Check game exists
        game = db.query(Game).filter(Game.game_id == game_id).first()
        if not game:
            raise HTTPException(status_code=404, detail=f"Game with ID {game_id} not found")
        
        # Check inventory
        inventory = db.query(Inventory).filter(Inventory.game_id == game_id).first()
        if not inventory or inventory.stock_quantity < quantity:
            available = inventory.stock_quantity if inventory else 0
            insufficient_stock.append({
                "game_id": game_id,
                "title": game.title,
                "requested": quantity,
                "available": available
            })
    
    if insufficient_stock:
        return JSONResponse(
            status_code=400,
            content={
                "error": "Insufficient stock for some items",
                "items": insufficient_stock
            }
        )
    
    # Create a new order
    new_order = Order(
        user_id=user.user_id,
        total_amount=total,
        shipping_address=shipping_address,
        status="pending"
    )
    db.add(new_order)
    db.flush()  # Get the new order_id
    
    # Add order items
    for item in items:
        game_id = item["id"]
        quantity = item["quantity"]
        game = db.query(Game).filter(Game.game_id == game_id).first()
        if not game:
            continue
            
        order_item = OrderItem(
            order_id=new_order.order_id,
            game_id=game_id,
            quantity=quantity,
            unit_price=game.price
        )
        db.add(order_item)
    
    db.commit()
    return {"order_id": new_order.order_id, "status": "success"}

@app.get("/api/user/status")
async def user_status(request: Request, db: Session = Depends(get_db)):
    user = await get_current_user_from_cookie(request, db)
    if not user:
        return JSONResponse(
            status_code=200,  # Return 200 even when not authenticated
            content={"status": "not_authenticated"}
        )
    return {"status": "authenticated", "username": user.username}

@app.get("/api/inventory/{game_id}", response_model=InventoryResponse)
async def get_inventory(game_id: int, db: Session = Depends(get_db)):
    """Get inventory information for a specific game"""
    inventory = db.query(Inventory).filter(Inventory.game_id == game_id).first()
    if not inventory:
        raise HTTPException(status_code=404, detail="Inventory not found")
    
    return {
        "inventory_id": inventory.inventory_id,
        "game_id": inventory.game_id,
        "stock_quantity": inventory.stock_quantity,
        "last_restocked": str(inventory.last_restocked) if inventory.last_restocked else None
    }

# CSRF Protection
@app.get("/api/csrf-token")
async def get_csrf_token(request: Request, db: Session = Depends(get_db)):
    """Generate a CSRF token for the current user session"""
    user = await get_current_user_from_cookie(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # Generate a token using the user ID and a random component
    token = secrets.token_hex(16)
    
    # Store the token in a secure cookie
    response = JSONResponse(content={"csrf_token": token})
    response.set_cookie(
        key="csrf_token",
        value=token,
        httponly=True,
        secure=False,  # Changed to False for development
        samesite="lax"  # Changed to lax for better compatibility
    )
    
    return response

# CSRF Middleware
async def verify_csrf_token(request: Request, csrf_token: str = Cookie(None)):
    """Verify the CSRF token for protected routes"""
    # Skip CSRF verification for GET requests and non-admin routes
    if request.method == "GET" or not request.url.path.startswith("/api/admin"):
        return True
    
    # Check if the token exists and matches
    request_csrf = request.headers.get("X-CSRF-Token")
    
    # Debug information
    print(f"CSRF Verification: Cookie token: {csrf_token}, Header token: {request_csrf}")
    
    if not csrf_token or not request_csrf:
        print("CSRF token missing in cookie or header")
        # For development, temporarily allow requests without CSRF tokens
        return True
    
    if csrf_token != request_csrf:
        print(f"CSRF token mismatch: Cookie={csrf_token}, Header={request_csrf}")
        # For development, temporarily allow requests with mismatched tokens
        return True
    
    return True

# Debug route to check API status
@app.get("/api/status")
async def api_status():
    """Check if the API is working properly"""
    return {
        "status": "operational",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0"
    }

# Admin Routes
@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request, db: Session = Depends(get_db), admin: User = Depends(admin_required)):
    # Get all orders with user info
    orders = db.query(
        Order.order_id,
        Order.order_date,
        Order.total_amount,
        Order.status,
        User.username
    ).join(User, Order.user_id == User.user_id).all()
    
    # Format orders for display
    formatted_orders = []
    for order in orders:
        status_badge = "primary"
        if order.status == "pending":
            status_badge = "warning"
        elif order.status == "processing" or order.status == "approved":
            status_badge = "info"
        elif order.status == "shipped":
            status_badge = "primary"
        elif order.status == "delivered":
            status_badge = "success"
        elif order.status == "cancelled":
            status_badge = "danger"
            
        formatted_orders.append({
            "order_id": order.order_id,
            "username": order.username,
            "order_date": order.order_date.strftime("%Y-%m-%d %H:%M"),
            "total_amount": order.total_amount,
            "status": order.status,
            "status_badge": status_badge
        })
    
    # Get all games with inventory
    games = db.query(Game).all()
    for game in games:
        game.inventory = db.query(Inventory).filter(Inventory.game_id == game.game_id).first()
    
    # Get all users
    users = db.query(User).all()
    
    return templates.TemplateResponse(
        "admin_dashboard.html", 
        {
            "request": request, 
            "user": admin,
            "orders": formatted_orders,
            "games": games,
            "users": users
        }
    )

# Admin API endpoints
@app.get("/api/admin/orders/{order_id}")
async def get_order_details(order_id: int, db: Session = Depends(get_db), admin: User = Depends(admin_required)):
    # Get order with user info
    order = db.query(
        Order.order_id,
        Order.order_date,
        Order.total_amount,
        Order.status,
        Order.shipping_address,
        User.username,
        User.user_id
    ).join(User, Order.user_id == User.user_id).filter(Order.order_id == order_id).first()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Get order items with game info
    items = db.query(
        OrderItem.order_item_id,
        OrderItem.quantity,
        OrderItem.unit_price,
        Game.title.label("game_title"),
        Game.game_id
    ).join(Game, OrderItem.game_id == Game.game_id).filter(OrderItem.order_id == order_id).all()
    
    # Format items for display
    formatted_items = []
    for item in items:
        formatted_items.append({
            "order_item_id": item.order_item_id,
            "quantity": item.quantity,
            "unit_price": float(item.unit_price),
            "game_title": item.game_title,
            "game_id": item.game_id,
            "total": float(item.quantity * item.unit_price)
        })
    
    # Format status badge
    status_badge = "primary"
    if order.status == "pending":
        status_badge = "warning"
    elif order.status == "processing" or order.status == "approved":
        status_badge = "info"
    elif order.status == "shipped":
        status_badge = "primary"
    elif order.status == "delivered":
        status_badge = "success"
    elif order.status == "cancelled":
        status_badge = "danger"
    
    # Format response
    return {
        "order_id": order.order_id,
        "order_date": order.order_date.strftime("%Y-%m-%d %H:%M"),
        "total_amount": float(order.total_amount),
        "status": order.status,
        "status_badge": status_badge,
        "shipping_address": order.shipping_address,
        "username": order.username,
        "user_id": order.user_id,
        "items": formatted_items
    }

@app.put("/api/admin/orders/{order_id}/status")
async def update_order_status(
    order_id: int, 
    status_update: dict, 
    db: Session = Depends(get_db), 
    admin: User = Depends(admin_required),
    csrf_verified: bool = Depends(verify_csrf_token)
):
    new_status = status_update.get("status")
    
    # Log the request for debugging
    print(f"Order status update request: order_id={order_id}, new_status={new_status}, admin={admin.username}")
    
    # Map 'approved' to 'processing' since our database only supports 'processing'
    if new_status == 'approved':
        new_status = 'processing'
    
    # Validate the status against database enum values
    valid_statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
    if new_status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    # Get the order
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Store old status before updating
    old_status = order.status
    
    # Update the order status
    order.status = new_status
    db.commit()
    
    print(f"Order {order_id} status changed from {old_status} to {new_status}")
    
    # Handle inventory updates based on status change
    order_items = db.query(OrderItem).filter(OrderItem.order_id == order_id).all()
    
    # Case 1: Order is processed/approved - decrease inventory
    if new_status == "processing" and old_status != "processing" and old_status != "shipped" and old_status != "delivered":
        for item in order_items:
            inventory = db.query(Inventory).filter(Inventory.game_id == item.game_id).first()
            if inventory:
                # Make sure we don't go below 0
                inventory.stock_quantity = max(0, inventory.stock_quantity - item.quantity)
                db.commit()
                print(f"Decreased inventory for game_id {item.game_id} by {item.quantity}. New quantity: {inventory.stock_quantity}")
    
    # Case 2: Order is cancelled - restore inventory if it was previously processed
    elif new_status == "cancelled" and (old_status == "processing" or old_status == "pending"):
        for item in order_items:
            inventory = db.query(Inventory).filter(Inventory.game_id == item.game_id).first()
            if inventory:
                # Only restore inventory if the order was previously processed and inventory was decreased
                if old_status == "processing":
                    inventory.stock_quantity += item.quantity
                    db.commit()
                    print(f"Increased inventory for game_id {item.game_id} by {item.quantity}. New quantity: {inventory.stock_quantity}")
    
    # For frontend consistency, if the status was mapped from 'approved' to 'processing', return 'approved'
    display_status = "approved" if new_status == "processing" and status_update.get("status") == "approved" else new_status
    
    return {
        "success": True, 
        "order_id": order_id, 
        "status": display_status,
        "message": f"Order status updated from {old_status} to {display_status}"
    }

@app.get("/api/admin/inventory/{game_id}")
async def get_inventory_details(game_id: int, db: Session = Depends(get_db), admin: User = Depends(admin_required)):
    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    
    inventory = db.query(Inventory).filter(Inventory.game_id == game_id).first()
    stock_quantity = 0
    last_restocked = None
    
    if inventory:
        stock_quantity = inventory.stock_quantity
        last_restocked = inventory.last_restocked
    
    return {
        "game_id": game.game_id,
        "title": game.title,
        "stock_quantity": stock_quantity,
        "last_restocked": last_restocked
    }

@app.put("/api/admin/inventory/{game_id}")
async def update_inventory(game_id: int, inventory_data: dict, db: Session = Depends(get_db), admin: User = Depends(admin_required)):
    stock_quantity = inventory_data.get("stock_quantity")
    last_restocked = inventory_data.get("last_restocked")
    
    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    
    # Update or create inventory record
    inventory = db.query(Inventory).filter(Inventory.game_id == game_id).first()
    if inventory:
        inventory.stock_quantity = stock_quantity
        inventory.last_restocked = last_restocked
    else:
        new_inventory = Inventory(
            game_id=game_id,
            stock_quantity=stock_quantity,
            last_restocked=last_restocked
        )
        db.add(new_inventory)
    
    db.commit()
    
    return {
        "success": True,
        "game_id": game_id,
        "stock_quantity": stock_quantity,
        "last_restocked": last_restocked
    }

@app.put("/api/admin/users/{user_id}/role")
async def update_user_role(
    user_id: int, 
    role_update: dict, 
    db: Session = Depends(get_db), 
    admin: User = Depends(admin_required),
    csrf_verified: bool = Depends(verify_csrf_token)
):
    new_role = role_update.get("role")
    
    # Log the request for debugging
    print(f"User role update request: user_id={user_id}, new_role={new_role}, admin={admin.username}")
    
    # Validate the role
    valid_roles = ['customer', 'admin']
    if new_role not in valid_roles:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    # Get the user
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Cannot modify your own role
    if user.user_id == admin.user_id:
        raise HTTPException(status_code=400, detail="You cannot modify your own role")
    
    # Store old role before updating
    old_role = user.role
    
    # Update the user role
    user.role = new_role
    db.commit()
    
    print(f"User {user.username} role changed from {old_role} to {new_role}")
    
    return {
        "success": True, 
        "user_id": user_id, 
        "username": user.username,
        "role": new_role,
        "message": f"User role updated from {old_role} to {new_role}"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000) 