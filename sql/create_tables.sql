CREATE TABLE IF NOT EXISTS raw_homicides (
      raw_id BIGSERIAL PRIMARY KEY,
      event_unique_id TEXT NOT NULL UNIQUE,
      objectid INT,
      occ_date_raw BIGINT,
      occ_year TEXT,
      occ_month TEXT,
      occ_day TEXT,
      occ_dow TEXT,
      occ_doy TEXT,
      division TEXT,
      homicide_type TEXT,
      hood_158 TEXT,
      neighbourhood_158 TEXT,
      hood_140 TEXT,
      neighbourhood_140 TEXT,
      long_wgs84 DOUBLE PRECISION,
      lat_wgs84 DOUBLE PRECISION,
      geometry_json JSONB,
      properties_json JSONB NOT NULL,
      extracted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
  );

CREATE TABLE IF NOT EXISTS dim_division(
	division_id SERIAL PRIMARY KEY,
	division_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS dim_date(
        date_id SERIAL PRIMARY KEY,
        full_date DATE NOT NULL UNIQUE,
	year INT,
	month INT 
);
CREATE TABLE IF NOT EXISTS dim_homicide_type(
        homicide_type_id SERIAL PRIMARY KEY,
        homicide_type TEXT NOT NULL UNIQUE 
);

CREATE TABLE IF NOT EXISTS fact_incidents(
	incident_id SERIAL PRIMARY KEY,
	division_id INT,
	date_id INT,
	homicide_type_id INT,
	FOREIGN KEY (division_id) REFERENCES dim_division(division_id),
	FOREIGN KEY (date_id) REFERENCES dim_date(date_id),
	FOREIGN KEY (homicide_type_id) REFERENCES dim_homicide_type(homicide_type_id)
)
