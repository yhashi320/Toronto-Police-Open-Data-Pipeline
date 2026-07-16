import requests
import pandas as pd
import logging
def extract():
    url = "https://services.arcgis.com/S9th0jAJ7bqgIRjw/arcgis/rest/services/Homicides_Open_Data_ASR_RC_TBL_002/FeatureServer/0/query?outFields=*&where=1%3D1&f=geojson"
    logging.info("Requesting Toronto homicide data from API")
    response = requests.get(url, timeout=30) # fetch data from api timeout after 30s
    response.raise_for_status() # If the API returns 404/500 Script stops
    logging.info("Extraction completed with status code %s", response.status_code)
    data = response.json()
    return data
if __name__ == '__main__':
    data = extract()
    print(data.keys())     #Top Level
    print(len(data['features'])) #Number of records
    print(data['features'][0])  #First record 


