import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import mean_absolute_error, mean_squared_error, mean_absolute_percentage_error
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings('ignore')

class DemandForecaster:
    """
    Phase 8: Workload Prediction Engine
    Implements a 3-stage forecasting pipeline for Workload Demand (CPU & RAM).
    """

    def generate_synthetic_history(self, n=500):
        """
        Generates historical workload metrics since real request_count
        and queue_length aren't in the default telemetry table.
        """
        now = datetime.now()
        timestamps = [now - timedelta(hours=i) for i in range(n-1, -1, -1)]
        
        # Base sinusoidal pattern + noise for diurnal variation
        t = np.arange(n)
        base_cpu = 40 + 20 * np.sin(2 * np.pi * t / 24) + np.random.normal(0, 5, n)
        base_ram = 50 + 15 * np.cos(2 * np.pi * t / 24) + np.random.normal(0, 3, n)
        
        # Derived metrics
        req_count = 1000 + base_cpu * 50 + np.random.normal(0, 100, n)
        queue_len = np.maximum(0, req_count - 2500) * 0.1 + np.random.normal(0, 2, n)
        
        df = pd.DataFrame({
            'timestamp': timestamps,
            'cpu_util': np.clip(base_cpu, 1, 100),
            'ram_util': np.clip(base_ram, 1, 100),
            'request_count': np.clip(req_count, 100, 5000),
            'queue_length': np.clip(queue_len, 0, 100)
        })
        
        # Feature Engineering (as specified in roadmap)
        df['previous_workload_cpu'] = df['cpu_util'].shift(1)
        df['previous_workload_ram'] = df['ram_util'].shift(1)
        
        df['rolling_mean_cpu'] = df['cpu_util'].rolling(window=3).mean()
        df['rolling_max_cpu'] = df['cpu_util'].rolling(window=3).max()
        
        df['rolling_mean_ram'] = df['ram_util'].rolling(window=3).mean()
        df['rolling_max_ram'] = df['ram_util'].rolling(window=3).max()
        
        return df.dropna().reset_index(drop=True)

    def evaluate(self, y_true, y_pred):
        mae = mean_absolute_error(y_true, y_pred)
        rmse = np.sqrt(mean_squared_error(y_true, y_pred))
        mape = mean_absolute_percentage_error(y_true, y_pred)
        return {"mae": round(mae, 3), "rmse": round(rmse, 3), "mape": round(mape * 100, 3)}

    def run_prediction_pipeline(self):
        df = self.generate_synthetic_history(n=500)
        
        # We want to predict t+1 (next hour demand)
        df['target_cpu'] = df['cpu_util'].shift(-1)
        df['target_ram'] = df['ram_util'].shift(-1)
        
        df_clean = df.dropna().copy()
        
        # Split train/test (last 24 periods for testing)
        train = df_clean.iloc[:-24]
        test = df_clean.iloc[-24:]
        
        # ==========================================
        # STAGE 1: Moving Average
        # ==========================================
        # Predicts next value as the current rolling mean
        ma_pred_cpu = test['rolling_mean_cpu'].values
        ma_pred_ram = test['rolling_mean_ram'].values
        
        ma_metrics_cpu = self.evaluate(test['target_cpu'], ma_pred_cpu)
        ma_metrics_ram = self.evaluate(test['target_ram'], ma_pred_ram)
        
        # ==========================================
        # STAGE 2: Exponential Smoothing
        # ==========================================
        # F_{t+1} = alpha * Y_t + (1-alpha) * F_t
        alpha = 0.5
        es_pred_cpu = []
        last_f_cpu = train['target_cpu'].iloc[-1]
        for y in test['cpu_util']:
            last_f_cpu = alpha * y + (1 - alpha) * last_f_cpu
            es_pred_cpu.append(last_f_cpu)
            
        es_pred_ram = []
        last_f_ram = train['target_ram'].iloc[-1]
        for y in test['ram_util']:
            last_f_ram = alpha * y + (1 - alpha) * last_f_ram
            es_pred_ram.append(last_f_ram)
            
        es_metrics_cpu = self.evaluate(test['target_cpu'], es_pred_cpu)
        es_metrics_ram = self.evaluate(test['target_ram'], es_pred_ram)
        
        # ==========================================
        # STAGE 3: XGBoost
        # ==========================================
        features = [
            'cpu_util', 'ram_util', 'request_count', 'queue_length',
            'previous_workload_cpu', 'rolling_mean_cpu', 'rolling_max_cpu'
        ]
        
        xgb_cpu = xgb.XGBRegressor(n_estimators=100, learning_rate=0.1, max_depth=3, random_state=42)
        xgb_cpu.fit(train[features], train['target_cpu'])
        xgb_pred_cpu = xgb_cpu.predict(test[features])
        xgb_metrics_cpu = self.evaluate(test['target_cpu'], xgb_pred_cpu)
        
        features_ram = [
            'cpu_util', 'ram_util', 'request_count', 'queue_length',
            'previous_workload_ram', 'rolling_mean_ram', 'rolling_max_ram'
        ]
        xgb_ram = xgb.XGBRegressor(n_estimators=100, learning_rate=0.1, max_depth=3, random_state=42)
        xgb_ram.fit(train[features_ram], train['target_ram'])
        xgb_pred_ram = xgb_ram.predict(test[features_ram])
        xgb_metrics_ram = self.evaluate(test['target_ram'], xgb_pred_ram)
        
        # Build Results Object
        results = [
            {
                "model_name": "Stage 1: Moving Average",
                "predicted_cpu": round(float(ma_pred_cpu[-1]), 2),
                "predicted_ram": round(float(ma_pred_ram[-1]), 2),
                "cpu_metrics": ma_metrics_cpu,
                "ram_metrics": ma_metrics_ram
            },
            {
                "model_name": "Stage 2: Exponential Smoothing",
                "predicted_cpu": round(float(es_pred_cpu[-1]), 2),
                "predicted_ram": round(float(es_pred_ram[-1]), 2),
                "cpu_metrics": es_metrics_cpu,
                "ram_metrics": es_metrics_ram
            },
            {
                "model_name": "Stage 3: XGBoost",
                "predicted_cpu": round(float(xgb_pred_cpu[-1]), 2),
                "predicted_ram": round(float(xgb_pred_ram[-1]), 2),
                "cpu_metrics": xgb_metrics_cpu,
                "ram_metrics": xgb_metrics_ram
            }
        ]
        
        # Build Chart Data
        chart_data = []
        for i in range(len(test)):
            chart_data.append({
                "time": test.iloc[i]['timestamp'].strftime("%H:%M"),
                "actual_cpu": round(float(test.iloc[i]['target_cpu']), 2),
                "ma_cpu": round(float(ma_pred_cpu[i]), 2),
                "es_cpu": round(float(es_pred_cpu[i]), 2),
                "xgb_cpu": round(float(xgb_pred_cpu[i]), 2)
            })
            
        return results, chart_data
