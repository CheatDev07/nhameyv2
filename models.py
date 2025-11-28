from pydantic import BaseModel, Field, EmailStr, validator
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime

# ===== Enums =====
class ReviewVoteType(str, Enum):
    HELPFUL = "helpful"
    UNHELPFUL = "unhelpful"

class ReviewReportReason(str, Enum):
    INAPPROPRIATE = "inappropriate"
    SPAM = "spam"
    FAKE = "fake"
    OFFENSIVE = "offensive"
    OTHER = "other"

class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"

# ===== Location Models =====
class LocationBase(BaseModel):
    name: str
    description: Optional[str] = None
    location_img: Optional[str] = None
    address: str
    city: str
    state: Optional[str] = None
    country: str
    postal_code: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    phone: Optional[str] = None
    email: Optional[EmailStr] = None

class LocationCreate(LocationBase):
    pass

class LocationUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    location_img: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    phone: Optional[str] = None
    email: Optional[EmailStr] = None

class Location(LocationBase):
    id: str
    created_at: datetime
    created_by: str
    restaurant_count: int = 0
    
    class Config:
        orm_mode = True

# ===== Restaurant Models =====
class RestaurantBase(BaseModel):
    name: str
    description: str
    location_id: str
    cuisine_types: List[str]
    phone: str
    email: Optional[EmailStr] = None
    website: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    price_range: str
    opening_hours: Dict[str, str]
    image_url: Optional[str] = None
    social_media: Optional[Dict[str, str]] = None
    features: Optional[List[str]] = None

class RestaurantCreate(RestaurantBase):
    pass

class RestaurantUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    cuisine_types: Optional[List[str]] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    website: Optional[str] = None
    price_range: Optional[str] = None
    opening_hours: Optional[Dict[str, str]] = None
    image_url: Optional[str] = None
    social_media: Optional[Dict[str, str]] = None
    features: Optional[List[str]] = None

class Restaurant(RestaurantBase):
    id: str
    created_at: datetime
    created_by: str
    average_rating: Optional[float] = None
    rating_count: int = 0
    is_trending: bool = False
    popularity_score: float = 0.0
    food_items_count: int = 0
    
    class Config:
        orm_mode = True

class RestaurantWithLocation(Restaurant):
    location: Optional[Location] = None

# ===== Food Item Models =====
class FoodItemBase(BaseModel):
    name: str
    description: str
    restaurant_id: str
    cuisine: str
    category: str = "food"
    drink_type: Optional[str] = None
    dietary_preferences: List[str] = []
    meal_types: List[str] = []
    price: float
    calories: Optional[int] = None
    protein: Optional[float] = None
    carbs: Optional[float] = None
    fat: Optional[float] = None
    ingredients: List[str] = []
    preparation_time_minutes: Optional[int] = None
    image_url: Optional[str] = None

class FoodItemCreate(FoodItemBase):
    pass

class FoodItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    cuisine: Optional[str] = None
    category: Optional[str] = None
    drink_type: Optional[str] = None
    dietary_preferences: Optional[List[str]] = None
    meal_types: Optional[List[str]] = None
    price: Optional[float] = None
    calories: Optional[int] = None
    protein: Optional[float] = None
    carbs: Optional[float] = None
    fat: Optional[float] = None
    ingredients: Optional[List[str]] = None
    preparation_time_minutes: Optional[int] = None
    image_url: Optional[str] = None
    available: Optional[bool] = None

class FoodItem(FoodItemBase):
    id: str
    created_at: datetime
    created_by: str
    average_rating: Optional[float] = None
    rating_count: int = 0
    is_trending: bool = False
    popularity_score: float = 0.0
    available: bool = True
    
    class Config:
        orm_mode = True

# ===== Review Models =====
class ReviewVote(BaseModel):
    id: str
    user_id: str
    rating_id: str
    vote_type: ReviewVoteType
    created_at: datetime
    
    class Config:
        orm_mode = True

class ReviewVoteCreate(BaseModel):
    vote_type: ReviewVoteType

class ReviewReport(BaseModel):
    id: str
    user_id: str
    rating_id: str
    reason: ReviewReportReason
    description: Optional[str] = None
    status: str = "pending"
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True

class ReviewReportCreate(BaseModel):
    reason: ReviewReportReason
    description: Optional[str] = None

class ReviewResponse(BaseModel):
    id: str
    rating_id: str
    user_id: str
    response_text: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True

class ReviewResponseCreate(BaseModel):
    response_text: str

class ReviewBase(BaseModel):
    user_id: str
    rating: float = Field(..., ge=1, le=5)
    review_text: str
    restaurant_id: Optional[str] = None
    food_item_id: Optional[str] = None

class ReviewCreate(ReviewBase):
    pass

class Review(ReviewBase):
    id: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    helpful_votes: int = 0
    unhelpful_votes: int = 0
    has_response: bool = False
    
    class Config:
        orm_mode = True

class ReviewAnalytics(BaseModel):
    total_reviews: int
    average_rating: float
    rating_distribution: Dict[str, int]
    recent_trend: float
    most_mentioned_keywords: List[Dict[str, Any]] = []

class ReviewFilterParams(BaseModel):
    min_rating: Optional[float] = None
    max_rating: Optional[float] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    sort_by: Optional[str] = "recent"
    has_response: Optional[bool] = None
    keywords: Optional[List[str]] = None
    
    class Config:
        orm_mode = True

# ===== User Models =====
class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str



class User(UserBase):
    id: str
    profile_image: Optional[str]=None
    role: UserRole = UserRole.USER
    created_at: datetime
    is_active: bool = True
    
    class Config:
        orm_mode = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: User


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    profile_image: Optional[str] = None
    location_image: Optional[str] = None
    username: Optional[str] = None
# ===== FoodPost Model =====
class FoodPostBase(BaseModel):
    title: str
    description: str
    recipe: str
    cooking_time_minutes: Optional[int] = None
    servings: Optional[int] = None
    ingredients: List[str] = []
    step_to_cook: List[str] = []
    difficulty_level: str = "medium"
    tags: List[str] = []
    image_url: Optional[str] = None

class FoodPostCreate(FoodPostBase):
    pass

class FoodPost(FoodPostBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    likes_count: int = 0
    
    class Config:
        orm_mode = True

# ===== Favorite Models =====
class FavoriteFoodBase(BaseModel):
    food_item_id: str

class FavoriteFoodCreate(FavoriteFoodBase):
    pass

class FavoriteFood(FavoriteFoodBase):
    id: str
    user_id: str
    added_at: datetime
    
    class Config:
        orm_mode = True

class FavoriteRestaurantBase(BaseModel):
    restaurant_id: str

class FavoriteRestaurantCreate(FavoriteRestaurantBase):
    pass

class FavoriteRestaurant(FavoriteRestaurantBase):
    id: str
    user_id: str
    added_at: datetime
    
    class Config:
        orm_mode = True

# ===== Composite Models =====
class LocationWithRestaurants(Location):
    restaurants: List[Restaurant] = []

class RestaurantWithFoods(Restaurant):
    location: Optional[Location] = None
    foods: List[FoodItem] = []
