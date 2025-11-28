from fastapi import FastAPI, File, HTTPException, Depends, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, Float, Integer, DateTime, Boolean, Text, ForeignKey, JSON, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime
from typing import List, Optional
import os
import math
import uuid
from dotenv import load_dotenv
from models import (
    FavoriteFood, FavoriteFoodCreate, FavoriteRestaurant, FavoriteRestaurantCreate, FoodPost, FoodPostCreate, Location, LocationCreate, LocationUpdate, LocationWithRestaurants,
    Restaurant, RestaurantCreate, RestaurantUpdate, RestaurantWithLocation, RestaurantWithFoods,
    FoodItem, FoodItemCreate, FoodItemUpdate,
    Review, ReviewCreate, ReviewVote, ReviewVoteCreate, ReviewReport, ReviewReportCreate,
    ReviewResponse, ReviewResponseCreate, ReviewAnalytics, ReviewFilterParams, Token, User, UserCreate, UserLogin, UserProfileUpdate
)
from auth import (
    hash_password, verify_password, create_access_token, 
    get_current_user, check_admin_role, get_current_user_optional, 
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from datetime import timedelta

# ===== Load environment variables =====
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://khmer_user:khmer_password@localhost:3770/khmer_food_db")
SECRET_KEY = os.getenv("SECRET_KEY", "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7")
DEBUG = os.getenv("DEBUG", "False") == "True"

# ===== Database Setup =====
engine = create_engine(
    DATABASE_URL,
    pool_size=int(os.getenv("DATABASE_POOL_SIZE", 5)),
    max_overflow=int(os.getenv("DATABASE_MAX_OVERFLO", 10)),
    pool_pre_ping=True
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ===== Database Models =====
class LocationDB(Base):
    __tablename__ = "locations"
    
    id = Column(String, primary_key=True, index=True)
    location_img = Column(Text, nullable=True)
    name = Column(String, index=True)
    description = Column(Text, nullable=True)
    address = Column(String)
    city = Column(String)
    state = Column(String, nullable=True)
    country = Column(String)
    postal_code = Column(String)
    latitude = Column(Float)
    longitude = Column(Float)
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    created_by = Column(String)
    
    restaurants = relationship("RestaurantDB", back_populates="location", cascade="all, delete-orphan")

class RestaurantDB(Base):
    __tablename__ = "restaurants"
    
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(Text)
    location_id = Column(String, ForeignKey("locations.id"), index=True)
    cuisine_types = Column(JSON)
    phone = Column(String)
    email = Column(String, nullable=True)
    website = Column(String, nullable=True)
    price_range = Column(String)
    opening_hours = Column(JSON)
    latitude = Column(Float)
    longitude = Column(Float)
    image_url = Column(String, nullable=True)
    social_media = Column(JSON, nullable=True)
    features = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    created_by = Column(String)
    average_rating = Column(Float, nullable=True)
    rating_count = Column(Integer, default=0)
    is_trending = Column(Boolean, default=False)
    popularity_score = Column(Float, default=0.0)
    
    location = relationship("LocationDB", back_populates="restaurants")
    food_items = relationship("FoodItemDB", back_populates="restaurant", cascade="all, delete-orphan")
    reviews = relationship("ReviewDB", back_populates="restaurant", cascade="all, delete-orphan")

class FoodItemDB(Base):
    __tablename__ = "food_items"
    
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(Text)
    restaurant_id = Column(String, ForeignKey("restaurants.id"), index=True)
    cuisine = Column(String)
    category = Column(String)
    drink_type = Column(String, nullable=True)
    step_to_cook = Column(JSON, default=[])
    meal_types = Column(JSON, default=[])
    price = Column(Float)
    calories = Column(Integer, nullable=True)
    protein = Column(Float, nullable=True)
    carbs = Column(Float, nullable=True)
    fat = Column(Float, nullable=True)
    ingredients = Column(JSON, default=[])
    preparation_time_minutes = Column(Integer, nullable=True)
    image_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    created_by = Column(String)
    average_rating = Column(Float, nullable=True)
    rating_count = Column(Integer, default=0)
    is_trending = Column(Boolean, default=False)
    popularity_score = Column(Float, default=0.0)
    available = Column(Boolean, default=True)
    
    restaurant = relationship("RestaurantDB", back_populates="food_items")
    reviews = relationship("ReviewDB", back_populates="food_item", cascade="all, delete-orphan")

class ReviewDB(Base):
    __tablename__ = "reviews"
    
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)
    restaurant_id = Column(String, ForeignKey("restaurants.id"), nullable=True)
    food_item_id = Column(String, ForeignKey("food_items.id"), nullable=True)
    rating = Column(Float)
    review_text = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, nullable=True)
    helpful_votes = Column(Integer, default=0)
    unhelpful_votes = Column(Integer, default=0)
    has_response = Column(Boolean, default=False)
    
    restaurant = relationship("RestaurantDB", back_populates="reviews")
    food_item = relationship("FoodItemDB", back_populates="reviews")

class UserDB(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    full_name = Column(String, nullable=True)
    hashed_password = Column(String)
    role = Column(String, default="user")
    profile_image = Column(String, nullable=True,default=None)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    
    food_posts = relationship("FoodPostDB", back_populates="user", cascade="all, delete-orphan")
    favorite_foods = relationship("FavoriteFoodDB", back_populates="user", cascade="all, delete-orphan")
    favorite_restaurants = relationship("FavoriteRestaurantDB", back_populates="user", cascade="all, delete-orphan")

class FoodPostDB(Base):
    __tablename__ = "food_posts"
    
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    title = Column(String, index=True)
    description = Column(Text)
    recipe = Column(Text)
    cooking_time_minutes = Column(Integer, nullable=True)
    servings = Column(Integer, nullable=True)
    ingredients = Column(JSON, default=[])
    difficulty_level = Column(String, default="medium")
    tags = Column(JSON, default=[])
    image_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, nullable=True)
    likes_count = Column(Integer, default=0)
    
    user = relationship("UserDB", back_populates="food_posts")

class FavoriteFoodDB(Base):
    __tablename__ = "favorite_foods"
    
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    food_item_id = Column(String, ForeignKey("food_items.id"), index=True)
    added_at = Column(DateTime, default=datetime.now)
    
    user = relationship("UserDB", back_populates="favorite_foods")
    food_item = relationship("FoodItemDB")

class FavoriteRestaurantDB(Base):
    __tablename__ = "favorite_restaurants"
    
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    restaurant_id = Column(String, ForeignKey("restaurants.id"), index=True)
    added_at = Column(DateTime, default=datetime.now)
    
    user = relationship("UserDB", back_populates="favorite_restaurants")
    restaurant = relationship("RestaurantDB")

Base.metadata.create_all(bind=engine)

# ===== FastAPI Setup =====
app = FastAPI(
    title="Food Recommendation API",
    description="API for managing locations, restaurants, food items, reviews, food posts, and favorites",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== Dependency =====
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ===== Helper Functions =====
def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two coordinates in kilometers"""
    R = 6371
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))
    return R * c

def generate_id(prefix: str) -> str:
    """Generate a unique ID with prefix"""
    return f"{prefix}_{int(datetime.now().timestamp() * 1000)}_{uuid.uuid4().hex[:8]}"

# ===== Health Check =====
# @app.get("/health")
# def health_check():
#     """Health check endpoint"""
#     return {"status": "healthy", "version": "1.0.0"}

# ===== AUTHENTICATION ENDPOINTS =====
@app.post("/auth/register", response_model=User, status_code=status.HTTP_201_CREATED)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    # Check if user already exists
    existing_user = db.query(UserDB).filter(
        (UserDB.email == user.email) | (UserDB.username == user.username)
    ).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email or username already registered")
    
    db_user = UserDB(
        id=generate_id("user"),
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        profile_image="https://wallpapers.com/images/hd/placeholder-profile-icon-8qmjk1094ijhbem9.jpg",
        hashed_password=hash_password(user.password)
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: User

@app.post("/auth/login", response_model=LoginResponse)  
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """Login user"""
    user = db.query(UserDB).filter(UserDB.email == credentials.email).first()
    
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    
    # Create access token
    access_token = create_access_token(
        data={"user_id": user.id, "email": user.email}
    )
    
    # Return response - FastAPI will convert UserDB to User Pydantic model
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user  
    }

@app.get("/auth/me", response_model=User)
def get_me(current_user: UserDB = Depends(get_current_user)):
    """Get current user profile"""
    return current_user


# Update user profile
@app.put("/auth/profile", response_model=dict)
async def update_user_profile(
    profile_data: UserProfileUpdate,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user = db.query(UserDB).filter(UserDB.id == current_user.id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update only provided fields
    if profile_data.full_name is not None:
        user.full_name = profile_data.full_name
    if profile_data.profile_image is not None:
        user.profile_image = profile_data.profile_image
    if profile_data.location_image is not None:
        user.location_image = profile_data.location_image
    if profile_data.username is not None:
        # Check if username is already taken
        existing_user = db.query(UserDB).filter(
            UserDB.username == profile_data.username,
            UserDB.id != current_user.id
        ).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Username already taken")
        user.username = profile_data.username
    
    db.commit()
    db.refresh(user)
    
    return {
        "message": "Profile updated successfully",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "profile_image": user.profile_image,
            "location_image": user.location_image,
            "role": user.role
        }
    }

# Upload profile image endpoint (if using file upload)
@app.post("/auth/profile/upload-image")
async def upload_profile_image(
    file: UploadFile = File(...),
    image_type: str = Query(..., regex="^(profile|location)$"),  # 'profile' or 'location'
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Save file (adjust path as needed)
    file_extension = file.filename.split(".")[-1]
    file_name = f"{current_user.id}_{image_type}_{datetime.now().timestamp()}.{file_extension}"
    file_path = f"uploads/users/{file_name}"
    
    os.makedirs("uploads/users", exist_ok=True)
    
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    # Update user record
    user = db.query(UserDB).filter(UserDB.id == current_user.id).first()
    if image_type == "profile":
        user.profile_image = file_path
    else:
        user.location_image = file_path
    
    db.commit()
    
    return {"message": f"{image_type} image uploaded", "file_path": file_path}

# ===== LOCATION ENDPOINTS =====
@app.post("/locations", response_model=Location, status_code=status.HTTP_201_CREATED)
def create_location(location: LocationCreate, current_user: UserDB = Depends(check_admin_role), db: Session = Depends(get_db)):
    """Create a new location (Admin only)"""
    db_location = LocationDB(
        id=generate_id("loc"),
        **location.dict(),
        created_by=current_user.id
    )
    db.add(db_location)
    db.commit()
    db.refresh(db_location)
    return db_location

@app.get("/locations/{location_id}", response_model=Location)
def get_location(location_id: str, db: Session = Depends(get_db)):
    """Get a specific location (Public)"""
    location = db.query(LocationDB).filter(LocationDB.id == location_id).first()
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    return location

@app.get("/locations", response_model=List[Location])
def list_locations(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """List all locations (Public)"""
    locations = db.query(LocationDB).offset(skip).limit(limit).all()
    return locations

@app.put("/locations/{location_id}", response_model=Location)
def update_location(location_id: str, location: LocationUpdate, current_user: UserDB = Depends(check_admin_role), db: Session = Depends(get_db)):
    """Update a location (Admin only)"""
    db_location = db.query(LocationDB).filter(LocationDB.id == location_id).first()
    if not db_location:
        raise HTTPException(status_code=404, detail="Location not found")
    
    update_data = location.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_location, field, value)
    
    db.add(db_location)
    db.commit()
    db.refresh(db_location)
    return db_location

@app.delete("/locations/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_location(location_id: str, current_user: UserDB = Depends(check_admin_role), db: Session = Depends(get_db)):
    """Delete a location (Admin only)"""
    db_location = db.query(LocationDB).filter(LocationDB.id == location_id).first()
    if not db_location:
        raise HTTPException(status_code=404, detail="Location not found")
    
    db.delete(db_location)
    db.commit()

@app.get("/locations/nearby/search", response_model=List[LocationWithRestaurants])
def search_nearby_locations(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(5, gt=0),
    db: Session = Depends(get_db)
):
    """Find locations within a radius (Public)"""
    locations = db.query(LocationDB).all()
    nearby = []
    
    for location in locations:
        distance = haversine_distance(latitude, longitude, location.latitude, location.longitude)
        if distance <= radius_km:
            restaurants = db.query(RestaurantDB).filter(RestaurantDB.location_id == location.id).all()
            nearby.append((distance, LocationWithRestaurants(**location.__dict__, restaurants=restaurants)))
    
    nearby.sort(key=lambda x: x[0])
    return [loc for _, loc in nearby]

@app.get("/locations/{location_id}/restaurants", response_model=LocationWithRestaurants)
def get_location_with_restaurants(location_id: str, db: Session = Depends(get_db)):
    """Get a location with all its restaurants (Public)"""
    location = db.query(LocationDB).filter(LocationDB.id == location_id).first()
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    
    restaurants = db.query(RestaurantDB).filter(RestaurantDB.location_id == location_id).all()
    return LocationWithRestaurants(**location.__dict__, restaurants=restaurants)

# ===== RESTAURANT ENDPOINTS =====
@app.post("/restaurants", response_model=Restaurant, status_code=status.HTTP_201_CREATED)
def create_restaurant(restaurant: RestaurantCreate, current_user: UserDB = Depends(check_admin_role), db: Session = Depends(get_db)):
    """Create a new restaurant (Admin only)"""
    location = db.query(LocationDB).filter(LocationDB.id == restaurant.location_id).first()
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    
    db_restaurant = RestaurantDB(
        id=generate_id("rest"),
        **restaurant.dict(),
        created_by=current_user.id
    )
    db.add(db_restaurant)
    db.commit()
    db.refresh(db_restaurant)
    return db_restaurant

@app.get("/restaurants/{restaurant_id}", response_model=RestaurantWithLocation)
def get_restaurant(restaurant_id: str, db: Session = Depends(get_db)):
    """Get a specific restaurant (Public)"""
    restaurant = db.query(RestaurantDB).filter(RestaurantDB.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    location = db.query(LocationDB).filter(LocationDB.id == restaurant.location_id).first()
    # Create response with proper model conversion
    restaurant_dict = {
        column.name: getattr(restaurant, column.name) 
        for column in restaurant.__table__.columns
    }
    
    location_dict = {
        column.name: getattr(location, column.name) 
        for column in location.__table__.columns
    } if location else None
    
    return RestaurantWithLocation(**restaurant_dict, location=location_dict)
    # return RestaurantWithLocation(**restaurant.__dict__, location=location)

@app.get("/restaurants", response_model=List[Restaurant])
def list_restaurants(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """List all restaurants (Public)"""
    restaurants = db.query(RestaurantDB).offset(skip).limit(limit).all()
    return restaurants

@app.put("/restaurants/{restaurant_id}", response_model=Restaurant)
def update_restaurant(restaurant_id: str, restaurant: RestaurantUpdate, current_user: UserDB = Depends(check_admin_role), db: Session = Depends(get_db)):
    """Update a restaurant (Admin only)"""
    db_restaurant = db.query(RestaurantDB).filter(RestaurantDB.id == restaurant_id).first()
    if not db_restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    update_data = restaurant.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_restaurant, field, value)
    
    db.add(db_restaurant)
    db.commit()
    db.refresh(db_restaurant)
    return db_restaurant

@app.delete("/restaurants/{restaurant_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_restaurant(restaurant_id: str, current_user: UserDB = Depends(check_admin_role), db: Session = Depends(get_db)):
    """Delete a restaurant (Admin only)"""
    db_restaurant = db.query(RestaurantDB).filter(RestaurantDB.id == restaurant_id).first()
    if not db_restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    db.delete(db_restaurant)
    db.commit()

@app.get("/restaurants/{restaurant_id}/foods", response_model=RestaurantWithFoods)
def get_restaurant_with_foods(restaurant_id: str, db: Session = Depends(get_db)):
    """Get a restaurant with all its food items (Public)"""
    restaurant = db.query(RestaurantDB).filter(RestaurantDB.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    location = db.query(LocationDB).filter(LocationDB.id == restaurant.location_id).first()
    foods = db.query(FoodItemDB).filter(FoodItemDB.restaurant_id == restaurant_id).all()
    return RestaurantWithFoods(**restaurant.__dict__, location=location, foods=foods)

# ===== FOOD ITEM ENDPOINTS =====
@app.post("/food-items", response_model=FoodItem, status_code=status.HTTP_201_CREATED)
def create_food_item(food_item: FoodItemCreate, current_user: UserDB = Depends(check_admin_role), db: Session = Depends(get_db)):
    """Create a new food item (Admin only)"""
    restaurant = db.query(RestaurantDB).filter(RestaurantDB.id == food_item.restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    db_food = FoodItemDB(
        id=generate_id("food"),
        **food_item.dict(),
        created_by=current_user.id
    )
    db.add(db_food)
    db.commit()
    db.refresh(db_food)
    return db_food

@app.get("/food-items/{food_id}", response_model=FoodItem)
def get_food_item(food_id: str, db: Session = Depends(get_db)):
    """Get a specific food item (Public)"""
    food = db.query(FoodItemDB).filter(FoodItemDB.id == food_id).first()
    if not food:
        raise HTTPException(status_code=404, detail="Food item not found")
    return food

@app.get("/food-items", response_model=List[FoodItem])
def list_food_items(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """List all food items (Public)"""
    foods = db.query(FoodItemDB).offset(skip).limit(limit).all()
    return foods

@app.put("/food-items/{food_id}", response_model=FoodItem)
def update_food_item(food_id: str, food_item: FoodItemUpdate, current_user: UserDB = Depends(check_admin_role), db: Session = Depends(get_db)):
    """Update a food item (Admin only)"""
    db_food = db.query(FoodItemDB).filter(FoodItemDB.id == food_id).first()
    if not db_food:
        raise HTTPException(status_code=404, detail="Food item not found")
    
    update_data = food_item.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_food, field, value)
    
    db.add(db_food)
    db.commit()
    db.refresh(db_food)
    return db_food

@app.delete("/food-items/{food_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_food_item(food_id: str, current_user: UserDB = Depends(check_admin_role), db: Session = Depends(get_db)):
    """Delete a food item (Admin only)"""
    db_food = db.query(FoodItemDB).filter(FoodItemDB.id == food_id).first()
    if not db_food:
        raise HTTPException(status_code=404, detail="Food item not found")
    
    db.delete(db_food)
    db.commit()

@app.get("/restaurants/{restaurant_id}/food-items", response_model=List[FoodItem])
def get_restaurant_food_items(restaurant_id: str, skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """Get all food items from a restaurant (Public)"""
    restaurant = db.query(RestaurantDB).filter(RestaurantDB.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    foods = db.query(FoodItemDB).filter(FoodItemDB.restaurant_id == restaurant_id).offset(skip).limit(limit).all()
    return foods

# ===== REVIEW ENDPOINTS =====
@app.post("/reviews", response_model=Review, status_code=status.HTTP_201_CREATED)
def create_review(review: ReviewCreate, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new review (Authenticated users only)"""
    if review.restaurant_id:
        restaurant = db.query(RestaurantDB).filter(RestaurantDB.id == review.restaurant_id).first()
        if not restaurant:
            raise HTTPException(status_code=404, detail="Restaurant not found")
    
    if review.food_item_id:
        food = db.query(FoodItemDB).filter(FoodItemDB.id == review.food_item_id).first()
        if not food:
            raise HTTPException(status_code=404, detail="Food item not found")
    
    db_review = ReviewDB(
        id=generate_id("review"),
        user_id=current_user.id,
        **{k: v for k, v in review.dict().items() if k != 'user_id'}
    )
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    return db_review

@app.get("/reviews/{review_id}", response_model=Review)
def get_review(review_id: str, db: Session = Depends(get_db)):
    """Get a specific review (Public)"""
    review = db.query(ReviewDB).filter(ReviewDB.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    return review

@app.get("/restaurants/{restaurant_id}/reviews", response_model=List[Review])
def get_restaurant_reviews(restaurant_id: str, skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """Get all reviews for a restaurant (Public)"""
    reviews = db.query(ReviewDB).filter(ReviewDB.restaurant_id == restaurant_id).offset(skip).limit(limit).all()
    return reviews

@app.get("/food-items/{food_id}/reviews", response_model=List[Review])
def get_food_item_reviews(food_id: str, skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """Get all reviews for a food item (Public)"""
    reviews = db.query(ReviewDB).filter(ReviewDB.food_item_id == food_id).offset(skip).limit(limit).all()
    return reviews

@app.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(review_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete a review (Own review or Admin only)"""
    db_review = db.query(ReviewDB).filter(ReviewDB.id == review_id).first()
    if not db_review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    if db_review.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this review")
    
    db.delete(db_review)
    db.commit()

# ===== FOOD POST ENDPOINTS =====
@app.post("/food-posts", response_model=FoodPost, status_code=status.HTTP_201_CREATED)
def create_food_post(post: FoodPostCreate, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new food post/recipe (Authenticated users only)"""
    db_post = FoodPostDB(
        id=generate_id("post"),
        user_id=current_user.id,
        **post.dict()
    )
    db.add(db_post)
    db.commit()
    db.refresh(db_post)
    return db_post

@app.get("/food-posts/{post_id}", response_model=FoodPost)
def get_food_post(post_id: str, db: Session = Depends(get_db)):
    """Get a specific food post (Public)"""
    post = db.query(FoodPostDB).filter(FoodPostDB.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Food post not found")
    return post

@app.get("/food-posts", response_model=List[FoodPost])
def list_food_posts(skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """List all food posts (Public)"""
    posts = db.query(FoodPostDB).order_by(FoodPostDB.created_at.desc()).offset(skip).limit(limit).all()
    return posts

@app.get("/users/{user_id}/food-posts", response_model=List[FoodPost])
def get_user_food_posts(user_id: str, skip: int = 0, limit: int = 10, db: Session = Depends(get_db)):
    """Get all food posts from a specific user (Public)"""
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    posts = db.query(FoodPostDB).filter(FoodPostDB.user_id == user_id).order_by(FoodPostDB.created_at.desc()).offset(skip).limit(limit).all()
    return posts

@app.put("/food-posts/{post_id}", response_model=FoodPost)
def update_food_post(post_id: str, post_update: FoodPostCreate, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update a food post (Own post or Admin only)"""
    db_post = db.query(FoodPostDB).filter(FoodPostDB.id == post_id).first()
    if not db_post:
        raise HTTPException(status_code=404, detail="Food post not found")
    
    if db_post.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to update this post")
    
    update_data = post_update.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.now()
    for field, value in update_data.items():
        setattr(db_post, field, value)
    
    db.add(db_post)
    db.commit()
    db.refresh(db_post)
    return db_post

@app.delete("/food-posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_food_post(post_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete a food post (Own post or Admin only)"""
    db_post = db.query(FoodPostDB).filter(FoodPostDB.id == post_id).first()
    if not db_post:
        raise HTTPException(status_code=404, detail="Food post not found")
    
    if db_post.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this post")
    
    db.delete(db_post)
    db.commit()

# ===== FAVORITES ENDPOINTS =====
@app.post("/favorites/foods", response_model=FavoriteFood, status_code=status.HTTP_201_CREATED)
def add_favorite_food(fav: FavoriteFoodCreate, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Add a food item to favorites (Authenticated users only)"""
    food = db.query(FoodItemDB).filter(FoodItemDB.id == fav.food_item_id).first()
    if not food:
        raise HTTPException(status_code=404, detail="Food item not found")
    
    # Check if already favorited
    existing = db.query(FavoriteFoodDB).filter(
        (FavoriteFoodDB.user_id == current_user.id) & 
        (FavoriteFoodDB.food_item_id == fav.food_item_id)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already in favorites")
    
    db_fav = FavoriteFoodDB(
        id=generate_id("fav"),
        user_id=current_user.id,
        **fav.dict()
    )
    db.add(db_fav)
    db.commit()
    db.refresh(db_fav)
    return db_fav

@app.delete("/favorites/foods/{food_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite_food(food_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Remove a food item from favorites"""
    db_fav = db.query(FavoriteFoodDB).filter(
        (FavoriteFoodDB.user_id == current_user.id) & 
        (FavoriteFoodDB.food_item_id == food_id)
    ).first()
    if not db_fav:
        raise HTTPException(status_code=404, detail="Favorite not found")
    
    db.delete(db_fav)
    db.commit()

@app.get("/favorites/foods", response_model=List[FavoriteFood])
def get_favorite_foods(skip: int = 0, limit: int = 10, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all favorite foods for current user"""
    favorites = db.query(FavoriteFoodDB).filter(FavoriteFoodDB.user_id == current_user.id).offset(skip).limit(limit).all()
    return favorites

@app.post("/favorites/restaurants", response_model=FavoriteRestaurant, status_code=status.HTTP_201_CREATED)
def add_favorite_restaurant(fav: FavoriteRestaurantCreate, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Add a restaurant to favorites (Authenticated users only)"""
    restaurant = db.query(RestaurantDB).filter(RestaurantDB.id == fav.restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    
    # Check if already favorited
    existing = db.query(FavoriteRestaurantDB).filter(
        (FavoriteRestaurantDB.user_id == current_user.id) & 
        (FavoriteRestaurantDB.restaurant_id == fav.restaurant_id)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already in favorites")
    
    db_fav = FavoriteRestaurantDB(
        id=generate_id("fav"),
        user_id=current_user.id,
        **fav.dict()
    )
    db.add(db_fav)
    db.commit()
    db.refresh(db_fav)
    return db_fav

@app.delete("/favorites/restaurants/{restaurant_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite_restaurant(restaurant_id: str, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Remove a restaurant from favorites"""
    db_fav = db.query(FavoriteRestaurantDB).filter(
        (FavoriteRestaurantDB.user_id == current_user.id) & 
        (FavoriteRestaurantDB.restaurant_id == restaurant_id)
    ).first()
    if not db_fav:
        raise HTTPException(status_code=404, detail="Favorite not found")
    
    db.delete(db_fav)
    db.commit()

@app.get("/favorites/restaurants", response_model=List[FavoriteRestaurant])
def get_favorite_restaurants(skip: int = 0, limit: int = 10, current_user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all favorite restaurants for current user"""
    favorites = db.query(FavoriteRestaurantDB).filter(FavoriteRestaurantDB.user_id == current_user.id).offset(skip).limit(limit).all()
    return favorites




