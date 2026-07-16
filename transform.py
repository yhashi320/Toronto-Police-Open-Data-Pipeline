import pandas as pd

def transform(data):
    #pull features from data
    features = data['features']

    #extract only properties within features
    records = [f['properties'] for f in features]

    df = pd.DataFrame(records)

    #Rename columns
    df =(df.rename(columns={
        'DIVISION': "division_name",
        'HOMICIDE_TYPE': 'homicide_type',
        'OCC_DATE': 'full_date'}))
    
    #Converting date
    df['full_date'] = pd.to_datetime(df['full_date'], unit='ms', errors='coerce').dt.normalize()

    #Drop rows missing key fields
    df = df.dropna(subset=['full_date', 'division_name', 'homicide_type']).copy()

    #Derive date parts
    df['year'] = df['full_date'].dt.year
    df['month'] = df['full_date'].dt.month
    
    # Keep only needed columns
    df = df[["full_date", 'division_name', 'homicide_type', 'year', 'month']].copy() 
    
    # DIMENSION: Division
    dim_division = (df[['division_name']]
                    .drop_duplicates()
                    .sort_values('division_name')
                    .reset_index(drop=True))
    
    dim_division['division_id'] = dim_division.index +1
    dim_division = dim_division[['division_id', 'division_name']]
    
    #DIMENSION: Date
    dim_date = (df[['full_date', 'year','month']]
                .drop_duplicates()
                .sort_values('full_date')
                .reset_index(drop=True)
                )
    
    dim_date['date_id'] = dim_date.index +1
    dim_date = dim_date[['date_id', 'full_date', 'year', 'month']]
    
    #DIMENSION: Homicide_type
    dim_homicide_type = (df[['homicide_type']]
                         .drop_duplicates() 
                         .sort_values('homicide_type') #sort by homicide type
                         .reset_index(drop=True)) # reset index since out of order by sorting homicide type
    
    dim_homicide_type['homicide_type_id'] = dim_homicide_type.index +1
    dim_homicide_type = dim_homicide_type[['homicide_type_id', 'homicide_type']]

    #FACT TABLE

    fact_incidents = df.copy()

    fact_incidents = fact_incidents.merge(dim_division, on='division_name', how='left')
    fact_incidents = fact_incidents.merge(dim_homicide_type, on='homicide_type', how='left')
    fact_incidents = fact_incidents.merge(dim_date, on=['full_date', 'year', 'month'], how='left')

    fact_incidents['incident_id'] = range(1, len(fact_incidents) + 1)

    fact_incidents = fact_incidents[['incident_id', 'division_id', 'homicide_type_id', 'date_id']]
    
    return {
        'dim_division': dim_division,
        'dim_homicide_type': dim_homicide_type,
        "dim_date": dim_date,
        "fact_incidents": fact_incidents,
    }

if __name__ == "__main__":
    from extract import extract

    raw_data = extract()
    transformed = transform(raw_data)

    for table_name, table_df in transformed.items():
        print(f"\n{table_name}")
        print(table_df.head())
