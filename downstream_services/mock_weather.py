import asyncio
import uvicorn
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Mock Weather Service")

WEATHER_DATA = {
    "delhi":   {"city": "Delhi",   "temp_c": 42, "condition": "Scorching Hot", "humidity": 30},
    "mumbai":  {"city": "Mumbai",  "temp_c": 31, "condition": "Humid",         "humidity": 85},
    "london":  {"city": "London",  "temp_c": 15, "condition": "Cloudy",        "humidity": 70},
    "newyork": {"city": "New York","temp_c": 22, "condition": "Sunny",         "humidity": 55},
    "tokyo":   {"city": "Tokyo",   "temp_c": 28, "condition": "Partly Cloudy", "humidity": 65},
}

@app.get("/weather/{city}")
async def get_weather(city: str):
    await asyncio.sleep(0.2)   # simulate slow external API (200ms)
    data = WEATHER_DATA.get(city.lower())
    if not data:
        raise HTTPException(status_code=404, detail=f"Weather data not found for {city}")
    return data

if __name__ == "__main__":
    uvicorn.run("mock_weather:app", host="0.0.0.0", port=8002, reload=True)