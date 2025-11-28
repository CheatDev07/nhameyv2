from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
from uuid import uuid4
from datetime import datetime
from models import Location, LocationCreate, LocationUpdate, LocationWithRestaurants
import math

router = APIRouter(prefix="/locations", tags=["locations"])

# Sample data storage
locations_db = {}
restaurants_db = {}

@router.post("/", response_model=Location, status_code=status.HTTP_201_CREATED)
async def create_location(location: LocationCreate, current_user = Depends(lambda: "user")):
    """Create a new location with coordinates"""
    location_id = str(uuid4())
    db_location = Location(
        id=location_id,
        **location.dict(),
        created_at=datetime.now(),
        created_by=current_user,
        restaurant_count=0
    )
    locations_db[location_id] = db_location
    return db_location

@router.get("/", response_model=List[Location])
async def list_locations(
    latitude: Optional[float] = Query(None, ge=-90, le=90),
    longitude: Optional[float] = Query(None, ge=-180, le=180),
    radius_km: Optional[float] = Query(None, gt=0),
    city: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100)
):
    """List locations with optional geographic filtering"""
    results = list(locations_db.values())
    
    # Filter by city
    if city:
        results = [loc for loc in results if loc.city.lower() == city.lower()]
    
    # Filter by radius (haversine distance)
    if latitude is not None and longitude is not None and radius_km:
        def haversine_distance(lat1, lon1, lat2, lon2):
            R = 6371  # Earth's radius in kilometers
            phi1 = math.radians(lat1)
            phi2 = math.radians(lat2)
            delta_phi = math.radians(lat2 - lat1)
            delta_lambda = math.radians(lon2 - lon1)
            
            a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            return R * c
        
        results = [
            loc for loc in results 
            if haversine_distance(latitude, longitude, loc.latitude, loc.longitude) <= radius_km
        ]
    
    return results[skip:skip+limit]

@router.get("/{location_id}", response_model=LocationWithRestaurants)
async def get_location(location_id: str):
    """Get a specific location with all its restaurants"""
    if location_id not in locations_db:
        raise HTTPException(status_code=404, detail="Location not found")
    
    location = locations_db[location_id]
    restaurants = [r for r in restaurants_db.values() if r.location_id == location_id]
    
    return LocationWithRestaurants(
        **location.dict(),
        restaurants=restaurants
    )

@router.put("/{location_id}", response_model=Location)
async def update_location(location_id: str, location_update: LocationUpdate, current_user = Depends(lambda: "user")):
    """Update a location's details"""
    if location_id not in locations_db:
        raise HTTPException(status_code=404, detail="Location not found")
    
    db_location = locations_db[location_id]
    update_data = location_update.dict(exclude_unset=True)
    
    updated_location = db_location.copy(update={**update_data})
    locations_db[location_id] = updated_location
    return updated_location

@router.delete("/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_location(location_id: str, current_user = Depends(lambda: "user")):
    """Delete a location"""
    if location_id not in locations_db:
        raise HTTPException(status_code=404, detail="Location not found")
    
    # Check if location has restaurants
    has_restaurants = any(r.location_id == location_id for r in restaurants_db.values())
    if has_restaurants:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete location with existing restaurants"
        )
    
    del locations_db[location_id]

@router.get("/search/nearby", response_model=List[LocationWithRestaurants])
async def search_nearby_locations(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(5, gt=0, le=100),
    limit: int = Query(20, ge=1, le=100)
):
    """Search for locations near a specific coordinate"""
    def haversine_distance(lat1, lon1, lat2, lon2):
        R = 6371
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)
        
        a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return R * c
    
    nearby = []
    for location in locations_db.values():
        distance = haversine_distance(latitude, longitude, location.latitude, location.longitude)
        if distance <= radius_km:
            restaurants = [r for r in restaurants_db.values() if r.location_id == location.id]
            nearby.append((distance, LocationWithRestaurants(**location.dict(), restaurants=restaurants)))
    
    nearby.sort(key=lambda x: x[0])
    return [loc for _, loc in nearby[:limit]]
