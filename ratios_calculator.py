#%%
import sys
import numpy as np

sys.path.append(r"C:\Users\FRANKDISLA\Documents\Python 2\ML bankruptcy prediccion - Copy\sec_scraper.py")

import sec_scraper as sec  
# Use the function
tickers = ["FLNC", "STEM"]
ratios_df = sec.get_Panel_Data_for_ticker(tickers)

#%%

def calculate_ratios(df):
    """
    Computes the financial ratios specified in the PDF using the 
    standardized columns from the column_map.
    
    Returns:
    pd.DataFrame
        A dataframe containing ONLY the calculated ratios (and the ticker),
        dropping all original financial columns.
    """

# 1. Liquidity Ratios

    # Work on a copy to avoid SettingWithCopy warnings
    df = df.copy()
    # List to track which columns we want to keep at the end
    ratio_columns = []
    
    # Acid Test
    # Check if ALL required columns exist in the DataFrame
    ratio_columns.append('Acid Test')
    if all(col in df.columns for col in ['Total Current Assets', 'Inventory', 'Total Current Liabilities']):
        df['Acid Test'] = (df['Total Current Assets'] - df['Inventory']) / df['Total Current Liabilities']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['Acid Test'] = np.nan

    # General liquidity ratio
    ratio_columns.append('General Liquidity Ratio')
    if all(col in df.columns for col in ['Total Current Assets', 'Total Current Liabilities']):
        df['General Liquidity Ratio'] = df['Total Current Assets'] / df['Total Current Liabilities']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['General Liquidity Ratio'] = np.nan

    # Cash Ratio
    ratio_columns.append('Cash Ratio')
    if all(col in df.columns for col in ['Cash', 'Total Current Liabilities']):
        df['Cash Ratio'] = df['Cash'] / df['Total Current Liabilities']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['Cash Ratio'] = np.nan

    # Working Capital
    ratio_columns.append('Working Capital')
    if all(col in df.columns for col in ['Total Current Assets', 'Total Current Liabilities']):
        df['Working Capital'] = df['Total Current Assets'] - df['Total Current Liabilities']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['Working Capital'] = np.nan

# 2. Solvency Ratios

    # Debt Ratio
    ratio_columns.append('Debt Ratio')
    if all(col in df.columns for col in ['Total Liabilities', 'Total Assets']):
        df['Debt Ratio'] = df['Total Liabilities'] / df['Total Assets']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['Debt Ratio'] = np.nan

    # Debt Quality Ratio
    ratio_columns.append('Debt Quality Ratio')
    if all(col in df.columns for col in ['Total Liabilities', 'Total Current Liabilities']):
        df['Debt Quality Ratio'] = df['Total Current Liabilities'] / df['Total Liabilities']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['Debt Quality Ratio'] = np.nan

    # Solvency/Guarantee Ratio
    ratio_columns.append('Guarantee Ratio')
    if all(col in df.columns for col in ['Total Liabilities', 'Total Current Liabilities']):
        df['Guarantee Ratio'] = df['Total Assets'] / df['Total Liabilities']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['Guarantee Ratio'] = np.nan

    # Financial Autonomy Ratio
    ratio_columns.append('Financial Autonomy')
    if all(col in df.columns for col in ['Total Equity', 'Total Liabilities']):
        df['Financial Autonomy'] = df['Total Equity'] / df['Total Liabilities']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['Financial Autonomy'] = np.nan


# 3. Profitability Ratios

    
    # Economic profitability (ROA)
    # Beneficio Antes de Intereses e Impuestos
    ratio_columns.append('ROA (Economic Profitability)')
    if all(col in df.columns for col in ['EBIT', 'Total Assets']):
        df['ROA (Economic Profitability)'] = df['EBIT'] / df['Total Assets']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['ROA (Economic Profitability)'] = np.nan

    # Financial profitability (ROE)
    ratio_columns.append('ROE (Financial Profitability)')
    if all(col in df.columns for col in ['Net Income', 'Total Equity']):
        df['ROE (Financial Profitability)'] = df['Net Income'] / df['Total Equity']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['ROE (Financial Profitability)'] = np.nan


# 4. EXTRAS (Found in typical PDF contexts)
    
    # Sales margin  (ROS)
    ratio_columns.append('Return on Sales (ROS)')
    if all(col in df.columns for col in ['Net Income', 'Revenue']):
        df['Return on Sales (ROS)'] = df['Net Income'] / df['Revenue']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['Return on Sales (ROS)'] = np.nan

    # Asset Turnover
    ratio_columns.append('Asset Turnover')
    if all(col in df.columns for col in ['Revenue', 'Total Assets']):
        df['Asset Turnover'] = df['Revenue'] / df['Total Assets']
    else:
        # Create the column with NaNs so your code doesn't break later
        df['Asset Turnover'] = np.nan

    # We want to keep 'ticker' for identification + all the calculated ratios
    cols_to_keep = ['ticker'] + ratio_columns
    
    # Filter only the columns that actually exist (handling cases where 'ticker' might be missing)
    final_cols = [c for c in cols_to_keep if c in df.columns]

    return df[final_cols]



