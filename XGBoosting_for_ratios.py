#%%
import sys
import numpy as np

sys.path.append(r"C:\Users\FRANKDISLA\Documents\Python 2\ML bankruptcy prediccion - Copy\sec_scraper.py")
sys.path.append(r"C:\Users\FRANKDISLA\Documents\Python 2\ML bankruptcy prediccion - Copy\ratios_calculator.py")

import sec_scraper as sec  
import ratios_calculator as rc

# Use the function
tickers = ["FLNC", "STEM"]
test_ratios_df = sec.get_Panel_Data_for_ticker(tickers)

ratios_df = rc.calculate_financial_ratios(test_ratios_df)

#%%


