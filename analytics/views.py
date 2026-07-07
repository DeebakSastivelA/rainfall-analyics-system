from django.shortcuts import render
from django.http import HttpResponse, HttpResponseRedirect
from django.urls import reverse
import csv
from . import services
import datetime

def get_context_filters(request):
    """Helper snippet to parse GET params and return filter dicts"""
    subdivision = request.GET.get('subdivision', '')
    year = request.GET.get('year', '')
    
    filters = {}
    if subdivision:
        filters['subdivision'] = subdivision
    if year:
        filters['year'] = year
    
    filter_opts = services.get_filter_options()
    
    return {
        'filters_applied': filters,
        'filter_opts': filter_opts,
        'current_subdivision': subdivision,
        'current_year': year,
    }

def dashboard_view(request):
    ctx_filters = get_context_filters(request)
    filters = ctx_filters['filters_applied']
    
    df = services.get_filtered_data(filters)
    
    # Generate some simple charts
    annual_trend_chart = None
    subdivision_comparison = None
    
    if not df.empty:
        # Annual trend
        if 'YEAR' in df.columns and 'ANNUAL' in df.columns:
            trend_df = df.groupby('YEAR')['ANNUAL'].mean().reset_index()
            annual_trend_chart = services.create_line_chart(
                trend_df, 'YEAR', 'ANNUAL', 'Average Annual Rainfall Trend', 'Rainfall (mm)'
            )
            
        # Subdivision comparison (Bar chart)
        if 'SUBDIVISION' in df.columns and not ctx_filters.get('current_subdivision'):
            bars_df = df.groupby('SUBDIVISION')['ANNUAL'].mean().reset_index().sort_values('ANNUAL', ascending=False)
            subdivision_comparison = services.create_bar_chart(
                bars_df, 'SUBDIVISION', 'ANNUAL', 'Top Regions by Avg Annual Rainfall', 'Rainfall (mm)'
            )
            
        # Top level aggregates
        total_records = len(df)
        avg_annual = round(df['ANNUAL'].mean(), 2) if 'ANNUAL' in df.columns else 0
        avg_monsoon = round(df['Jun-Sep'].mean(), 2) if 'Jun-Sep' in df.columns else 0
    else:
        total_records = 0
        avg_annual = 0
        avg_monsoon = 0

    context = {
        **ctx_filters,
        'total_records': total_records,
        'avg_annual': avg_annual,
        'avg_monsoon': avg_monsoon,
        'annual_trend_chart': annual_trend_chart,
        'subdivision_comparison': subdivision_comparison,
        'active_tab': 'dashboard'
    }
    return render(request, 'dashboard.html', context)


def trends_view(request):
    ctx_filters = get_context_filters(request)
    filters = ctx_filters['filters_applied']
    
    df = services.get_filtered_data(filters)
    
    monthly_trend = None
    if not df.empty:
        months = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
        available_months = [m for m in months if m in df.columns]
        
        if available_months:
            month_avgs = []
            for m in available_months:
                month_avgs.append({'Month': m, 'Rainfall': df[m].mean()})
            
            import pandas as pd
            month_df = pd.DataFrame(month_avgs)
            monthly_trend = services.create_bar_chart(
                month_df, 'Month', 'Rainfall', 'Average Monthly Rainfall', 'Rainfall (mm)'
            )

    context = {
        **ctx_filters,
        'monthly_trend': monthly_trend,
        'active_tab': 'trends'
    }
    return render(request, 'trends.html', context)


def flood_analysis_view(request):
    ctx_filters = get_context_filters(request)
    filters = ctx_filters['filters_applied']
    
    df = services.get_filtered_data(filters)
    risk_data = services.detect_flood_risk(df)
    
    context = {
        **ctx_filters,
        'risk_data': risk_data,
        'active_tab': 'flood'
    }
    return render(request, 'flood_analysis.html', context)


def reports_view(request):
    """
    Handles rendering the reports UI, and triggers CSV download if format=csv
    """
    if request.GET.get('format') == 'csv':
        filters = get_context_filters(request)['filters_applied']
        df = services.get_filtered_data(filters)
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="rainfall_report_{datetime.datetime.now().strftime("%Y%m%d%H%M%S")}.csv"'
        
        if not df.empty:
            # write CSV
            df.to_csv(path_or_buf=response, index=False)
        else:
            writer = csv.writer(response)
            writer.writerow(['No data available for the selected filters'])
            
        return response

    ctx_filters = get_context_filters(request)
    context = {
        **ctx_filters,
        'active_tab': 'reports'
    }
    return render(request, 'reports.html', context)


def map_view(request):
    ctx_filters = get_context_filters(request)
    filters = ctx_filters['filters_applied']
    
    # Get regional averages
    df = services.get_filtered_data(filters)
    region_data = {}
    if not df.empty and 'SUBDIVISION' in df.columns:
        grouped = df.groupby('SUBDIVISION')['ANNUAL'].mean().reset_index()
        for idx, row in grouped.iterrows():
            region_data[row['SUBDIVISION'].upper()] = round(row['ANNUAL'], 2)
            
    context = {
        **ctx_filters,
        'region_data': region_data,
        'active_tab': 'map'
    }
    return render(request, 'map.html', context)
