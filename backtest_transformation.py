import numpy as np
import pandas as pd
import logging

logger = logging.getLogger(__name__)

class FastFourierTransformer:
    def __init__(self, window: int = 252):
        self.window_size = window
        self.stats = {}

    def normalize_metric(self, raw_df: pd.DataFrame, skip_validation: bool = False) -> pd.DataFrame:
        """
        Normalize metric using rolling window FFT

        Args:
            raw_df: DataFrame with ['timestamp', 'value'] columns
            skip_validation: If True, skips input validation (use when input is pre-validated)

        Returns:
            DataFrame with ['timestamp', 'value'] columns
        """
        try:
            # Shallow copy to avoid modifying input
            df = raw_df.copy()

            # Convert to DataFrame if Series
            if isinstance(df, pd.Series):
                df = df.to_frame(name='value')
                df.index.name = 'timestamp'
                df = df.reset_index()

            # Validate input unless skipped
            if not skip_validation:
                self._validate_input(df)

            # Convert timestamp to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])

            # Calculate rolling FFT normalization
            prices_series = df['value'].values
            normalized_prices = self._apply_rolling_fft(prices_series)

            # Update result DataFrame
            df['value'] = normalized_prices

            return df
        except Exception as e:
            logger.error(e)
            raise

    def _apply_rolling_fft(self, series: np.ndarray) -> np.ndarray:
        """
        Apply rolling FFT normalization using vectorized operations.
        Returns NaN for initial period (window_size-1 days).
        Output is scaled to [-1,1] range.
        """
        # Convert series to numpy array
        series = np.asarray(series)
        n = len(series)
        window = self.window_size

        # Initialize output array with NaN
        normalized = np.full(n, np.nan)

        # Create strided array for rolling windows
        shape = (n - window + 1, window)
        strides = (series.strides[0], series.strides[0])
        windows = np.lib.stride_tricks.as_strided(series, shape=shape, strides=strides)

        # Compute FFT for all windows at once
        fft_results = np.fft.fft(windows, axis=1)
        magnitudes = np.abs(fft_results)

        # Calculate normalization factors
        norm_factors = np.linalg.norm(magnitudes, axis=1) / np.sqrt(window)

        # Normalize the last price in each window
        current_prices = series[window - 1:]
        normalized[window - 1:] = np.where(norm_factors > 0, current_prices / norm_factors, 0)

        return normalized

    def _validate_input(self, df: pd.DataFrame):
        """Validate input data"""
        if not isinstance(df, pd.DataFrame):
            raise TypeError("Input must be a pandas DataFrame")

        required_cols = ['timestamp', 'value']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"DataFrame must contain '{col}' column")

        if df.empty:
            raise ValueError("DataFrame is empty")

        if df['value'].isnull().any():
            raise ValueError("Close prices contain NaN values")

def apply_transformation(temp_df, factor_column, transformations, transformation_window):
    """Apply specified transformations to the factor column."""
    if not transformations:
        return temp_df

    if 'cumsum' in transformations and transformation_window:
        temp_df[factor_column] = temp_df[factor_column].rolling(transformation_window).sum()
    if 'roc' in transformations and transformation_window:
        temp_df[factor_column] = temp_df[factor_column].pct_change(periods=transformation_window)
    if 'fft' in transformations and transformation_window:
        fft_input_df = pd.DataFrame({
            'timestamp': temp_df.index,
            'value': temp_df[factor_column]
        })
        fft = FastFourierTransformer(window=transformation_window)
        fft_output_df = fft.normalize_metric(fft_input_df, skip_validation=True)
        temp_df[factor_column] = fft_output_df['value'].values
    if 'log' in transformations:
        temp_df[factor_column] = np.where(
            temp_df[factor_column] > 0,
            np.log(temp_df[factor_column].clip(lower=1e-6)),
            -np.log(np.abs(temp_df[factor_column]).clip(lower=1e-6)))
    if 'rolling_ma' in transformations and transformation_window:
        temp_df[factor_column] = temp_df[factor_column].rolling(transformation_window,
                                                               min_periods=transformation_window).mean()
    if 'inverse' in transformations:
        # Calculate inverse transformation: 1/x (with small epsilon to avoid division by zero)
        temp_df[factor_column] = 1.0 / (temp_df[factor_column] + 1e-6)
    return temp_df