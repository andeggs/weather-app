Weather App - Precipitation Forecast
=====================================

A simple web application that displays the precipitation probability for the next hour in Kingston, London. Built with Flask and the Open-Meteo API.

Features
--------
- Displays real-time precipitation probability for the next hour
- Modern, responsive web interface
- Automatic data refresh on page load
- Caching for improved performance
- Error handling and retry logic

Architecture
------------
- Backend: Python Flask application (app.py)
- Frontend: HTML/CSS/JavaScript (templates/index.html)
- API: Open-Meteo Forecast API (free, no API key required)
- Location: Kingston, London (coordinates: 51.4123°N, -0.3007°W)

API Endpoints
-------------
GET /
    Returns the main webpage with precipitation forecast interface

GET /api/weather
    Returns JSON with next hour's precipitation probability:
    {
        "precipitation_probability": 45.0,
        "next_hour": "2024-01-15 14:00:00",
        "location": "Kingston, London"
    }

Setup & Installation
--------------------
1. Install dependencies:
   pip install -r requirements.txt

2. Run the application locally:
   python app.py
   
   The app will be available at http://localhost:5000

Dependencies
------------
- flask==3.0.0          # Web framework
- gunicorn==21.2.0      # Production WSGI server
- requests              # HTTP library
- openmeteo-requests    # Open-Meteo API client
- pandas               # Data manipulation
- requests-cache       # Response caching (1 hour)
- retry-requests       # Automatic retry on failures

Project Structure
----------------
weather-app/
├── app.py              # Flask application and API routes
├── requirements.txt    # Python dependencies
├── Procfile           # Railway deployment configuration
├── railway.toml       # Railway build configuration
├── templates/
│   └── index.html     # Frontend webpage
└── README.txt         # This file

Deployment
----------
The application is deployed on Railway with automatic deployments from GitHub:

1. Code is stored locally and pushed to GitHub repository
2. Railway monitors the GitHub repository for changes
3. On push, Railway automatically:
   - Builds the application using nixpacks
   - Installs dependencies from requirements.txt
   - Starts the app with gunicorn (as defined in Procfile)
4. Live URL: https://web-production-fb4f.up.railway.app/

Technical Details
-----------------
- Uses Open-Meteo API for weather data (no API key required)
- Implements request caching (1 hour expiry) to reduce API calls
- Includes retry logic (5 retries with exponential backoff)
- Processes hourly forecast data using pandas DataFrame
- Extracts the first forecast hour as "next hour" precipitation probability
