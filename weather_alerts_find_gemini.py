import csv
import json
import requests
import os

# --- CONFIGURATION ---
API_KEY = "XXX"  # Replace with your actual WeatherAPI key
INPUT_CSV = "city_lat_long.csv"
FINAL_OUTPUT_FILE = "final_all_alerts.json"
OUTPUT_DIR = "alert_files"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

def get_weather_alerts(lat, long):
    """
    Calls the WeatherAPI alerts endpoint using Lat/Long coordinates.
    """
    base_url = "http://api.weatherapi.com/v1/alerts.json"
    
    # Construct the query parameter as "Lat,Long"
    q_param = f"{lat},{long}"
    
    params = {
        "key": API_KEY,
        "q": q_param
    }
    
    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error calling API for coordinates {q_param}: {e}")
        return None

def main():
    all_alerts_collected = []

    try:
        with open(INPUT_CSV, mode='r', newline='', encoding='utf-8') as csvfile:
            # specifically looking for headers: name, Lat, Long
            reader = csv.DictReader(csvfile)
            
            # Simple check to ensure headers exist
            required_headers = {'name', 'Lat', 'Long'}
            if not reader.fieldnames or not required_headers.issubset(set(reader.fieldnames)):
                print(f"Error: CSV must contain headers: {required_headers}")
                print(f"Found: {reader.fieldnames}")
                return

            print("Processing rows...")

            for row in reader:
                # Extract data and strip whitespace
                name = row['name'].strip()
                lat = row['Lat'].strip()
                long = row['Long'].strip()

                if not lat or not long:
                    print(f"Skipping {name}: Missing coordinates.")
                    continue

                print(f"Checking alerts for: {name} ({lat}, {long})")

                # 1. Pass data to API
                data = get_weather_alerts(lat, long)
                
                if data:
                    # 2. Check path for alerts
                    alerts_path = data.get("alerts", {}).get("alert", [])
                    
                    # Create a safe filename based on the 'name' column
                    safe_name = "".join([c for c in name if c.isalnum() or c in (' ', '-', '_')]).strip()
                    individual_file_path = os.path.join(OUTPUT_DIR, f"alert_{safe_name}.json")

                    if len(alerts_path) > 0:
                        # --- DATA PRESENT ---
                        print(f"  -> Alert found! Writing to {individual_file_path}")
                        
                        # Write alert data to specific file
                        with open(individual_file_path, 'w', encoding='utf-8') as f:
                            json.dump(alerts_path, f, indent=4)
                        
                        # Add to final aggregator
                        all_alerts_collected.append({
                            "name": name,
                            "lat": lat,
                            "long": long,
                            "alerts": alerts_path
                        })
                    else:
                        # --- NO DATA (Create Blank File) ---
                        print(f"  -> No alerts. Creating blank file: {individual_file_path}")
                        with open(individual_file_path, 'w') as f:
                            pass # Creates an empty file

    except FileNotFoundError:
        print(f"Error: The file {INPUT_CSV} was not found.")
        return

    # 3. Create final output file
    if all_alerts_collected:
        print(f"\nWriting final consolidated alerts to {FINAL_OUTPUT_FILE}...")
        with open(FINAL_OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(all_alerts_collected, f, indent=4)
    else:
        print("\nNo alerts were found for any location.")
        with open(FINAL_OUTPUT_FILE, 'w') as f:
            json.dump([], f)

if __name__ == "__main__":
    main()