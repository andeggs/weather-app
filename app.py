from flask import Flask, render_template, jsonify
import os
import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry

app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/weather')
def get_weather():
    try:
        # Setup the Open-Meteo API client with cache and retry on error
        cache_session = requests_cache.CachedSession('.cache', expire_after=3600)
        retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
        openmeteo = openmeteo_requests.Client(session=retry_session)

        # Make sure all required weather variables are listed here
        # The order of variables in hourly or daily is important to assign them correctly below
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": 51.4123,
            "longitude": -0.3007,
            "hourly": "precipitation_probability",
            "timezone": "Europe/London",
        }
        responses = openmeteo.weather_api(url, params=params)

        # Process first location
        response = responses[0]

        # Process hourly data
        hourly = response.Hourly()
        hourly_precipitation_probability = hourly.Variables(0).ValuesAsNumpy()

        hourly_data = {"date": pd.date_range(
            start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
            end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
            freq=pd.Timedelta(seconds=hourly.Interval()),
            inclusive="left"
        )}

        hourly_data["precipitation_probability"] = hourly_precipitation_probability

        hourly_dataframe = pd.DataFrame(data=hourly_data)
        
        # Get the next hour's precipitation probability (first row)
        next_hour = hourly_dataframe.iloc[0]
        next_hour_time = next_hour['date']
        next_hour_probability = float(next_hour['precipitation_probability'])
        
        return jsonify({
            'precipitation_probability': next_hour_probability,
            'next_hour': next_hour_time.strftime('%Y-%m-%d %H:%M:%S'),
            'location': 'Kingston, London'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500



if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    app.run(host='0.0.0.0', port=port, debug=True)
