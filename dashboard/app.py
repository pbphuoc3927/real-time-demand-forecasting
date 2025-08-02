# dashboard/app.py

import pandas as pd
from dash import Dash, html, dcc
import plotly.graph_objects as go
from datetime import datetime
import os

# ─── 1. Load & Normalize Historical Data ───────────────────────────────
live_path = r"C:\Users\phuoc\real-time-demand-forecasting\data\live_orders.csv"
df_raw = pd.read_csv(live_path)

# Clean column names
df_raw.columns = df_raw.columns.str.strip()

# Ensure we have 'ds' for date
if 'ds' in df_raw.columns:
    df_raw['ds'] = pd.to_datetime(df_raw['ds'])
else:
    # Fallback: use 'timestamp'
    df_raw['timestamp'] = pd.to_datetime(df_raw['timestamp'])
    df_raw['ds'] = df_raw['timestamp'].dt.normalize()

# Aggregate to daily demand
df_hist = (
    df_raw
    .groupby('ds', as_index=False)
    .agg(y=('quantity', 'sum'))
)

# ─── 2. Load Forecast Data ──────────────────────────────────────────────
fc_path = r"C:\Users\phuoc\real-time-demand-forecasting\outputs\forecast_results.csv"
df_forecast = pd.read_csv(fc_path)
df_forecast.columns = df_forecast.columns.str.strip()
df_forecast['ds'] = pd.to_datetime(df_forecast['ds'])

# ─── 3. Build Figures ────────────────────────────────────────────────────
# Figure 1: Actual vs Forecast
fig1 = go.Figure()
fig1.add_trace(go.Scatter(
    x=df_hist['ds'], y=df_hist['y'],
    mode='lines+markers', name='Actual Demand'
))
fig1.add_trace(go.Scatter(
    x=df_forecast['ds'], y=df_forecast['yhat'],
    mode='lines+markers', name='Forecast'
))
fig1.update_layout(
    title="Actual vs. Forecasted Daily Demand",
    xaxis_title="Date", yaxis_title="Quantity Sold"
)

# Figure 2: Residuals
df_merge = pd.merge(df_hist, df_forecast[['ds','yhat']], on='ds', how='inner')
df_merge['residual'] = df_merge['y'] - df_merge['yhat']
fig2 = go.Figure()
fig2.add_trace(go.Bar(
    x=df_merge['ds'], y=df_merge['residual'],
    name='Residual (Actual − Forecast)'
))
fig2.update_layout(
    title="Forecast Residuals Over Time",
    xaxis_title="Date", yaxis_title="Residual"
)

# ─── 4. Dash App Layout ──────────────────────────────────────────────────
app = Dash(__name__)
app.layout = html.Div(style={'margin': '2rem'}, children=[
    html.H1("📊 Real-Time Demand Forecast Dashboard", style={'textAlign': 'center'}),

    dcc.Graph(figure=fig1),
    dcc.Graph(figure=fig2),

    html.Div(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
             style={'textAlign': 'right', 'fontStyle': 'italic', 'marginTop': '1rem'})
])

# ─── 5. Run Server ───────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=False, port=8050)
