import pandas as pd
import numpy as np
from pymongo import MongoClient
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64

def get_db():
    client = MongoClient('mongodb://localhost:27017/')
    return client['imd_data']

def get_filter_options():
    db = get_db()
    collection = db['rainfall_records']
    subdivisions = collection.distinct('SUBDIVISION')
    years = collection.distinct('YEAR')
    # Filter out None values that might have sneaked in
    years = sorted([y for y in years if y is not None], reverse=True)
    subdivisions = sorted([s for s in subdivisions if s is not None])
    return {
        'subdivisions': subdivisions,
        'years': years
    }

def get_filtered_data(filters=None):
    db = get_db()
    collection = db['rainfall_records']
    query = {}
    
    if filters:
        if filters.get('subdivision'):
            query['SUBDIVISION'] = filters['subdivision']
        if filters.get('year'):
            try:
                query['YEAR'] = int(filters['year'])
            except ValueError:
                pass
                
    cursor = collection.find(query)
    df = pd.DataFrame(list(cursor))
    
    if len(df) > 0 and '_id' in df.columns:
        df = df.drop(columns=['_id'])
    
    return df

def aggregate_rainfall_data(filters=None):
    df = get_filtered_data(filters)
    if df.empty:
        return None

    # Calculate overall metrics
    annual_mean = df['ANNUAL'].mean() if 'ANNUAL' in df.columns else 0
    monsoon_mean = df['Jun-Sep'].mean() if 'Jun-Sep' in df.columns else 0
    
    
    # Calculate Year-wise trends if we have multiple years
    yearly_trends = df.groupby('YEAR')['ANNUAL'].mean().reset_index() if 'YEAR' in df.columns and 'ANNUAL' in df.columns else pd.DataFrame()
    
    return {
        'annual_mean': annual_mean,
        'monsoon_mean': monsoon_mean,
        'yearly_trends': yearly_trends,
        'total_records': len(df),
        'raw_df': df
    }

def detect_flood_risk(df):
    """
    Rule-based flood risk detection system without ML.
    Based on:
    - Rainfall intensity (ANNUAL)
    - Deviation from mean (Z-Score)
    """
    if df.empty or 'ANNUAL' not in df.columns or 'SUBDIVISION' not in df.columns:
        return []

    # Calculate global mean and std for the provided dataset
    global_mean = df['ANNUAL'].mean()
    global_std = df['ANNUAL'].std()
    
    if pd.isna(global_std) or global_std == 0:
        global_std = 1

    risk_data = []
    
    # Group by subdivision to get their risk profile
    grouped = df.groupby('SUBDIVISION')
    for name, group in grouped:
        sub_mean = group['ANNUAL'].mean()
        
        # Compute z-score of this subdivision compared to all India
        z_score = (sub_mean - global_mean) / global_std
        
        if z_score > 1.5:
            risk_level = 'High Risk'
            color = 'bg-red-500'
        elif z_score > 0.5:
            risk_level = 'Moderate Risk'
            color = 'bg-yellow-500'
        else:
            risk_level = 'Low Risk'
            color = 'bg-green-500'
            
        risk_data.append({
            'subdivision': name,
            'mean_annual': round(sub_mean, 2),
            'z_score': round(z_score, 2),
            'risk_level': risk_level,
            'color': color
        })
        
    # Sort by risk (High -> Moderate -> Low)
    risk_data.sort(key=lambda x: x['z_score'], reverse=True)
    return risk_data

def generate_base64_plot(fig):
    """Utility to convert a matplotlib figure to base64 string"""
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', transparent=True, dpi=100)
    buf.seek(0)
    b64_string = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return b64_string

def create_line_chart(df, x_col, y_col, title, ylabel):
    if df.empty or x_col not in df.columns or y_col not in df.columns:
        return None
        
    fig, ax = plt.subplots(figsize=(10, 4))
    
    # Sort by x first usually best for time series
    df_sorted = df.sort_values(by=x_col)
    
    # Plotting
    ax.plot(df_sorted[x_col], df_sorted[y_col], color='#3b82f6', linewidth=2, marker='o', markersize=4)
    
    # Formatting
    ax.set_title(title, fontsize=14, pad=15, color='#1f2937', fontweight='bold')
    ax.set_xlabel(x_col.capitalize(), fontsize=12, color='#4b5563')
    ax.set_ylabel(ylabel, fontsize=12, color='#4b5563')
    ax.grid(True, linestyle='--', alpha=0.6)
    
    # Clean spines
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    fig.tight_layout()
    return generate_base64_plot(fig)

def create_bar_chart(df, x_col, y_col, title, ylabel):
    if df.empty or x_col not in df.columns or y_col not in df.columns:
        return None
        
    fig, ax = plt.subplots(figsize=(10, 4))
    
    # Ensure it's not too crowded
    if len(df) > 15:
        df = df.head(15) # Show top 15
        
    bars = ax.bar(df[x_col], df[y_col], color='#10b981', alpha=0.8)
    
    ax.set_title(title, fontsize=14, pad=15, color='#1f2937', fontweight='bold')
    ax.set_xlabel(x_col.capitalize(), fontsize=12, color='#4b5563')
    ax.set_ylabel(ylabel, fontsize=12, color='#4b5563')
    ax.grid(axis='y', linestyle='--', alpha=0.6)
    
    # Rotate x labels if necessary
    plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    
    # Clean spines
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    fig.tight_layout()
    return generate_base64_plot(fig)
