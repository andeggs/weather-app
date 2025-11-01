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
            "hourly": ["precipitation_probability", "precipitation"],
            "timezone": "Europe/London",
        }
        responses = openmeteo.weather_api(url, params=params)

        # Process first location
        response = responses[0]

        # Process hourly data
        hourly = response.Hourly()
        hourly_precipitation_probability = hourly.Variables(0).ValuesAsNumpy()
        hourly_precipitation = hourly.Variables(1).ValuesAsNumpy()

        hourly_data = {"date": pd.date_range(
            start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
            end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
            freq=pd.Timedelta(seconds=hourly.Interval()),
            inclusive="left"
        )}

        hourly_data["precipitation_probability"] = hourly_precipitation_probability
        hourly_data["precipitation"] = hourly_precipitation

        hourly_dataframe = pd.DataFrame(data=hourly_data)
        
        # Filter for weekdays (Monday=0, Friday=4) and specific time windows
        # API returns forecasts for the hour starting at that time:
        # Hour 7 = forecast for 7am-8am, Hour 8 = forecast for 8am-9am
        # Hour 15 = forecast for 3pm-4pm
        hourly_dataframe['weekday'] = hourly_dataframe['date'].dt.weekday
        hourly_dataframe['hour'] = hourly_dataframe['date'].dt.hour
        
        # Filter for weekdays (Mon-Fri: 0-4) and time windows
        filtered = hourly_dataframe[
            (hourly_dataframe['weekday'] < 5) &  # Monday-Friday
            ((hourly_dataframe['hour'].isin([7, 8])) |  # 7am-8am and 8am-9am
             (hourly_dataframe['hour'] == 15))  # 3pm-4pm
        ]
        
        # Convert filtered results to list of dictionaries
        # Combine 7am-8am and 8am-9am into single morning entry with max values
        results = []
        
        # Group by date first
        grouped_by_date = {}
        for _, row in filtered.iterrows():
            date_key = row['date'].strftime('%Y-%m-%d')
            hour = row['date'].hour
            
            if date_key not in grouped_by_date:
                grouped_by_date[date_key] = {'morning': [], 'afternoon': []}
            
            if hour in [7, 8]:
                grouped_by_date[date_key]['morning'].append(row)
            elif hour == 15:
                grouped_by_date[date_key]['afternoon'].append(row)
        
        # Process each date group
        for date_key, groups in grouped_by_date.items():
            # Process morning entries (combine 7am and 8am)
            if groups['morning']:
                morning_rows = groups['morning']
                # Get max values
                max_prob = max(row['precipitation_probability'] for row in morning_rows)
                max_precip = max(row['precipitation'] for row in morning_rows)
                first_row = morning_rows[0]
                
                results.append({
                    'date': date_key,
                    'time': '07:00',
                    'time_range': '07:00-09:00',
                    'hour': 7,
                    'weekday': first_row['date'].strftime('%A'),
                    'precipitation_probability': float(max_prob),
                    'precipitation': float(max_precip)
                })
            
            # Process afternoon entry (3pm-4pm)
            if groups['afternoon']:
                row = groups['afternoon'][0]
                hour = row['date'].hour
                end_hour = (hour + 1) % 24
                time_range_start = f"{hour:02d}:00"
                time_range_end = f"{end_hour:02d}:00"
                
                results.append({
                    'date': date_key,
                    'time': row['date'].strftime('%H:%M'),
                    'time_range': f"{time_range_start}-{time_range_end}",
                    'hour': hour,
                    'weekday': row['date'].strftime('%A'),
                    'precipitation_probability': float(row['precipitation_probability']),
                    'precipitation': float(row['precipitation'])
                })
        
        return jsonify({
            'forecasts': results,
            'location': 'Kingston, London'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500



if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    app.run(host='0.0.0.0', port=port, debug=True)
