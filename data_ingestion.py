import pandas as pd
from pymongo import MongoClient
import sys
import numpy as np

def ingest_data(csv_file_path):
    print(f"Reading dataset: {csv_file_path}")
    try:
        # Load dataset
        df = pd.read_csv(csv_file_path)
        print(f"Loaded {len(df)} rows.")

        # Handle missing values: Fill numeric columns with their mean for the subdivision
        # For missing annual/seasonal values, we can recalculate or fill with 0. 
        # Using a simple fillna(0) for simplicity in visualization, but better to fill with NaN (None for MongoDB)
        # Using pandas replace to handle any 'NA' strings if they were parsed as objects
        df = df.replace('NA', np.nan)
        
        numeric_cols = df.columns.drop(['SUBDIVISION'])
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Replace remaining NaNs with None so PyMongo handles them as null
        df = df.replace({np.nan: None})

        # Connect to MongoDB
        print("Connecting to local MongoDB (localhost:27017)...")
        client = MongoClient('mongodb://localhost:27017/')
        
        # Create/use database and collection
        db = client['imd_data']
        collection = db['rainfall_records']

        # Clear existing data to prevent duplicates on rerun
        collection.delete_many({})
        print("Cleared existing records in 'rainfall_records' collection.")

        # Convert dataframe to dictionary records
        records = df.to_dict('records')

        # Insert records into MongoDB
        if records:
            collection.insert_many(records)
            print(f"Successfully inserted {len(records)} records into MongoDB.")
        else:
            print("No records found to insert.")

        # Create Indexes for fast querying
        print("Creating indexes on 'SUBDIVISION' and 'YEAR'...")
        collection.create_index('SUBDIVISION')
        collection.create_index('YEAR')
        
        print("Data ingestion complete!")

    except Exception as e:
        print(f"An error occurred: {e}")
        sys.exit(1)

if __name__ == "__main__":
    import os
    file_path = os.path.join(os.path.dirname(__file__), 'rainfall in india 1901-2015.csv')
    if os.path.exists(file_path):
        ingest_data(file_path)
    else:
        print(f"File not found: {file_path}")
        print("Please ensure the CSV file is in the same directory as this script.")
