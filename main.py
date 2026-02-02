#%%
import pandas as pd
import requests
import numpy as np
import logging
from bs4 import BeautifulSoup
import calendar 
import warnings
import time
#ticker = "WSM"

headers = {
  "User-Agent": "845628@unizar.es",
}

#%%
def cik_matching_ticker(ticker, headers=headers):
    """
    Given a ticker, returns the corresponding SEC CIK."""
    #Get a master dictionary with every company's ticker and CIK
    ticker_json = requests.get("https://www.sec.gov/files/company_tickers.json", headers=headers).json()
    #Standardize the tickets in the same format
    ticker = ticker.upper().replace(".", "-")
    #transforms SEC CIKs that are integers (e.g., 320193)
    #into a 10-digit string with leading zeros (e.g., 0000320193).
    for company in ticker_json.values():
        if company["ticker"]==ticker:
            cik = str(company["cik_str"]).zfill(10)
            return cik
    raise ValueError(f'Ticker {ticker} not found in SEC database')
#%%
def get_sudmission_data_for_ticker(ticker,headers=headers, only_filings_df=True):
    """
    Got all the company metadata (address, former names, exchanges, etc.):
    
       param only_filings_df: False to get all the raw metadata, True to get only the filings dataframe
    """
    # SEC needs CIK to know which company's data to retrieve
    cik = cik_matching_ticker(ticker)
    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    
    company_json = requests.get(url, headers=headers).json()
    if only_filings_df:
        # the df will contain only all the filings metadata
        return pd.DataFrame(company_json['filings']['recent'])
    return company_json

#%%
def get_filtered_filings(ticker, ten_k=True, just_accession_numbers=True, headers=headers):
    """ 
    Gets either 10-K or 10-Q filings for a given ticker, and the accession numbers if specified
    """
    # Get all filings df for the company
    company_filings_df = get_sudmission_data_for_ticker(ticker, only_filings_df=True, headers=headers)
    if ten_k:
        # It looks at the column named 'form'and keeps the rows where the value is exactly "10-K"
        df=company_filings_df[company_filings_df['form']=='10-K']
    else:
        # keeps the rows where the value is exactly "10-Q"
        df = company_filings_df[company_filings_df['form']=='10-Q']
    if just_accession_numbers:
        # This takes the column containing the dates and moves it to become 
        # the "row labels" of the table
        df = df.set_index('reportDate')
        # this gets only the accession numbers column
        accession_df=df['accessionNumber']
        return accession_df
    else:
        return df

#%% 
"""
This dictionary maps all those variations to a single, standardized name 
so the code can find the right table regardless of what the company decided to call it.
"""
# A map designed to solve a specific problem: Human Inconsistency.

statement_keys_map = {
    "balance_sheet": [
        "balance sheet",
        "balance sheets",
        "statement of financial position",
        "consolidated balance sheets",
        "consolidated balance sheet",
        "consolidated financial position",
        "consolidated balance sheets - southern",
        "consolidated statements of financial position",
        "consolidated statement of financial position",
        "consolidated statements of financial condition",
        "combined and consolidated balance sheet",
        "condensed consolidated balance sheets",
        "consolidated balance sheets, as of december 31",
        "dow consolidated balance sheets",
        "consolidated balance sheets (unaudited)",
        "consolidated statements of condition",
        "statements of condition", 
    ],
    "income_statement": [
        "income statement",
        "income statements",
        "statement of earnings (loss)",
        "statements of consolidated income",
        "consolidated statements of operations",
        "consolidated statement of operations",
        "consolidated statements of earnings",
        "consolidated statement of earnings",
        "consolidated statements of income",
        "consolidated statement of income",
        "consolidated income statements",
        "consolidated income statement",
        "condensed consolidated statements of earnings",
        "consolidated results of operations",
        "consolidated statements of income (loss)",
        "consolidated statements of income - southern",
        "consolidated statements of operations and comprehensive income",
        "consolidated statements of comprehensive income",
    ],
    "cash_flow_statement": [
        "cash flows statement",
        "cash flows statements",
        "statement of cash flows",
        "statements of consolidated cash flows",
        "consolidated statements of cash flows",
        "consolidated statement of cash flows",
        "consolidated statement of cash flow",
        "consolidated cash flows statements",
        "consolidated cash flow statements",
        "condensed consolidated statements of cash flows",
        "consolidated statements of cash flows (unaudited)",
        "consolidated statements of cash flows - southern",
    ],
}

column_map = {

    # BALANCE SHEET (Your List)
    # --- CASH & EQUIVALENTS ---
    'Cash': 'Cash',
    'Cash and cash equivalents': 'Cash',
    'Cash & cash equivalents': 'Cash',
    'Cash and Cash Equivalents': 'Cash',
    'Cash & Cash Equivalents': 'Cash',
    'Cash and equivalents': 'Cash',
    'Cash & equivalents': 'Cash',
    'Cash and cash equivalents at beginning of period': 'Cash',
    'Cash and cash equivalents at end of period': 'Cash',
    
    # --- RESTRICTED CASH ---
    'Restricted cash': 'Restricted Cash',
    'Restricted Cash': 'Restricted Cash',
    'Restricted cash and cash equivalents': 'Restricted Cash',
    'Cash and restricted cash': 'Total Cash & Restricted',
    
    # --- SHORT-TERM INVESTMENTS ---
    'Short-term investments': 'Short-Term Investments',
    'Marketable securities': 'Short-Term Investments',
    'Short-term marketable securities': 'Short-Term Investments',
    'Investments - current': 'Short-Term Investments',

    # --- ACCOUNTS RECEIVABLE ---
    'Accounts receivable': 'Accounts Receivable',
    'Accounts receivable, net': 'Accounts Receivable',
    'Accounts Receivable': 'Accounts Receivable',
    'Accounts Receivable, net': 'Accounts Receivable',
    'Trade receivables': 'Accounts Receivable',
    'Trade receivables, net': 'Accounts Receivable',
    'Receivables': 'Accounts Receivable',
    'Receivables, net': 'Accounts Receivable',
    'Receivables from contracts with customers': 'Accounts Receivable',
    'Customer receivables': 'Accounts Receivable',
    
    # --- INVENTORY ---
    'Inventory': 'Inventory',
    'Inventories': 'Inventory',
    'Inventory, net': 'Inventory',
    'Inventories, net': 'Inventory',
    'Merchandise inventory': 'Inventory',
    'Finished goods': 'Inventory',
    
    # --- CURRENT ASSETS ---
    'Current assets': 'Total Current Assets',
    'Total current assets': 'Total Current Assets',
    'Total Current Assets': 'Total Current Assets',
    
    # --- PP&E ---
    'Property and equipment': 'Net PP&E',
    'Property and equipment, net': 'Net PP&E',
    'Property, plant and equipment': 'Net PP&E',
    'Property, plant and equipment, net': 'Net PP&E',
    'Fixed assets': 'Net PP&E',
    'Fixed assets, net': 'Net PP&E',
    
    # --- TOTAL ASSETS ---
    'Total assets': 'Total Assets',
    'Total Assets': 'Total Assets',
    
    # --- ACCOUNTS PAYABLE ---
    'Accounts payable': 'Accounts Payable',
    'Accounts Payable': 'Accounts Payable',
    'Trade payables': 'Accounts Payable',
    'Accounts payable and accrued expenses': 'Accounts Payable',
    
    # --- CURRENT LIABILITIES ---
    'Current liabilities': 'Total Current Liabilities',
    'Total current liabilities': 'Total Current Liabilities',
    'Total Current Liabilities': 'Total Current Liabilities',
    
    # --- DEFERRED REVENUE ---
    'Deferred revenue': 'Deferred Revenue',
    'Deferred revenue, current': 'Deferred Revenue',
    'Contract liabilities': 'Deferred Revenue',
    'Contract liabilities, current': 'Deferred Revenue',
    'Unearned revenue': 'Deferred Revenue',
    
    # --- LONG-TERM DEBT ---
    'Long-term debt': 'Long-Term Debt',
    'Long-term debt, net': 'Long-Term Debt',
    'Notes payable': 'Long-Term Debt',
    'Notes payable, net of current portion': 'Long-Term Debt',
    'Convertible senior notes': 'Long-Term Debt',
    'Senior notes': 'Long-Term Debt',
    
    # --- TOTAL LIABILITIES ---
    'Total liabilities': 'Total Liabilities',
    'Total Liabilities': 'Total Liabilities',
    
    # --- EQUITY ---
    'Total equity': 'Total Equity',
    'Total Equity': 'Total Equity',
    'Total stockholders’ equity': 'Total Equity',
    "Total stockholders' equity": 'Total Equity',
    'Total Stockholders’ Equity': 'Total Equity',
    'Total shareholders’ equity': 'Total Equity',
    "Total shareholders' equity": 'Total Equity',
    'Total members’ equity': 'Total Equity',
    "Total members' equity": 'Total Equity',
    'Total deficit': 'Total Equity',
    'Total stockholders’ deficit': 'Total Equity',
    "Total stockholders' deficit": 'Total Equity',
    'Total stockholders’ equity (deficit)': 'Total Equity',
    
    # --- RETAINED EARNINGS ---
    'Retained earnings': 'Retained Earnings',
    'Retained Earnings': 'Retained Earnings',
    'Accumulated deficit': 'Retained Earnings',
    'Accumulated Deficit': 'Retained Earnings',
    'Accumulated earnings': 'Retained Earnings',
    'Retained earnings (accumulated deficit)': 'Retained Earnings',
    
    # --- ADDITIONAL PAID-IN CAPITAL ---
    'Additional paid-in capital': 'APIC',
    'Capital in excess of par value': 'APIC',
    'Paid-in capital': 'APIC',

    # INCOME STATEMENT 
    'Revenues': 'Revenue',
    'Total revenues': 'Revenue',
    'Net revenues': 'Revenue',
    'Sales': 'Revenue',
    'Net sales': 'Revenue',
    'Cost of revenues': 'Cost of Goods Sold',
    'Cost of sales': 'Cost of Goods Sold',
    'Cost of goods sold': 'Cost of Goods Sold',
    'Gross profit': 'Gross Profit',
    'Operating expenses': 'Operating Expenses',
    'Operating income': 'EBIT',
    'Income from operations': 'EBIT',
    'Loss from operations': 'EBIT',
    'Net income': 'Net Income',
    'Net loss': 'Net Income',
    'Net earnings': 'Net Income',
    'Interest expense': 'Interest Expense',
    'Income tax expense': 'Income Tax Expense',
 
    # CASH FLOW STATEMENT

    'Net cash provided by operating activities': 'Operating Cash Flow',
    'Net cash used in operating activities': 'Operating Cash Flow',
    'Net cash provided by (used in) operating activities': 'Operating Cash Flow',
    'Net cash provided by investing activities': 'Investing Cash Flow',
    'Net cash used in investing activities': 'Investing Cash Flow',
    'Net cash provided by financing activities': 'Financing Cash Flow',
    'Net cash used in financing activities': 'Financing Cash Flow',
    'Capital expenditures': 'Capex',
    'Payments for property and equipment': 'Capex',
    'Purchases of property and equipment': 'Capex',
    'Depreciation and amortization': 'Depreciation & Amortization'
}


#%%
def _get_file_name(report):
    """(internal helper function)
    Extracts the HTML or XML filename from a report element, prioritizing HTML.

    :param report: The XML/soup object representing a single report section from the filing_summary_soup.
    :return: The filename string (e.g., 'R2.htm') if a tag is found; otherwise, an empty string.
    """
    # It scans the report object looking for an XML tag named <HtmlFileName>
    html_file_name_tag = report.find("HtmlFileName")
    # If it doesn't find it, it looks for an XML tag named <XmlFileName>
    xml_file_name_tag = report.find("XmlFileName")

    if html_file_name_tag:
        return html_file_name_tag.text
    elif xml_file_name_tag:
        return xml_file_name_tag.text
    else:
        return ""

'''
def _is_statement_file(short_name_tag, long_name_tag, file_name):
    """(internal helper function)
    Determines if a specific document inside the filing is a "Financial Statement" or just a random table/note"""
    # It returns True only if all 4 of the conditions are met simultaneously
    return (
        short_name_tag is not None
        and long_name_tag is not None
        and file_name  # Check if file_name is not an empty string
        and "Statement" in long_name_tag.text # The full title of the report must contain the word "Statement"
    )'''
def _is_statement_file(short_name_tag, long_name_tag, file_name):
    """
    (internal helper) Determines if a document is a Financial Statement.
    UPDATED: Now accepts 'Balance Sheet' or 'Financial Position' in title,
    even if the word 'Statement' is missing (common in Bank 10-Ks).
    """
    if not (short_name_tag and long_name_tag and file_name):
        return False
        
    long_name = long_name_tag.text.lower()
    
    # Check for specific keywords usually found in financial statement titles
    # "Statement" is common, but "Consolidated Balance Sheets" might lack it.
    is_statement = (
        "statement" in long_name 
        or "balance sheet" in long_name
        or "financial position" in long_name
        or "operations" in long_name
        or "cash flow" in long_name
    )
    
    # Exclude common non-statement items that might match keywords
    # e.g. "Parenthetical Data" often contains "Balance Sheet" in the title
    is_parenthetical = "parenthetical" in long_name
    
    return is_statement and not is_parenthetical



#%%

def get_statement_file_names_in_filing_summary(ticker, accession_number, headers=headers):
    """It is a map builder: It goes to a specific SEC filing, opens its "Table of Contents",
      and creates a list of just the financial statements and their corresponding filenames."""

    try:
        # keeps the connection open to make multiple requests to the same server.
        session = requests.Session()
        cik = cik_matching_ticker(ticker)
        # the link to a specific filing's "Table of Contents"(a_n) of a specific company(cik)
        base_link = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession_number}"
        # lists every table and document in the submission.
        filing_summary_link = f"{base_link}/FilingSummary.xml"
        # session.get(...): Downloads the file .content: Gets the raw bytes
        # .decode("utf-8"): Translates those bytes into a readable string of text
        filing_summary_response = session.get(
            filing_summary_link, headers=headers
        ).content.decode("utf-8")
        # BeautifulSoup: Loads the raw text into a parser. 
        # "lxml-xml": This tells Python to use an XML parser because FilingSummary.xml is an XML file.
        filing_summary_soup = BeautifulSoup(filing_summary_response, "lxml-xml")
        statement_file_names_dict = {}

        # It scans the XML for every tag labeled <Report>
        for report in filing_summary_soup.find_all("Report"):
            # extract the filename (like R2.htm) from the current report.
            file_name = _get_file_name(report)
            # Finds the <ShortName> and <LongName> tags for the current report.
            short_name, long_name = report.find("ShortName"), report.find("LongName")

            # check if the current report is actually a financial statement
            if _is_statement_file(short_name, long_name, file_name):
                # If it passed the check, it adds it to the dictionary
                statement_file_names_dict[short_name.text.lower()] = file_name

        return statement_file_names_dict

    except requests.RequestException as e:
        print(f"An error occurred: {e}")
        return {}

#%%
def get_statement_soup(ticker, accession_number, statement_name, headers, statement_keys_map):
    
    """
    Downloads and parses the specific financial statement (e.g., Balance Sheet) from a filing.

    :param ticker: The company's stock ticker.
    :param accession_number: The unique 18-digit ID of the specific filing (e.g., "0000320193-23-000077").
    :param statement_name: The generic key for the statement type (e.g., 'balance_sheet', 'income_statement', 'cash_flow_statement').
    :param headers: The HTTP headers (must include User-Agent) required for SEC requests.
    :param statement_keys_map: A dictionary column_map generic statement names to lists of possible table titles.
    :return: A BeautifulSoup object containing the parsed HTML/XML of the requested statement.
    """

    session = requests.Session()

    cik = cik_matching_ticker(ticker)

    # The SEC Archive URL requires the number WITHOUT dashes
    clean_accession_number = str(accession_number).replace("-", "")

    base_link = f"https://www.sec.gov/Archives/edgar/data/{cik}/{clean_accession_number}"

    statement_file_name_dict = get_statement_file_names_in_filing_summary(
        ticker, accession_number, headers
    )
    # Initializes a variable to store the final URL, starting as empty.
    statement_link = None
    target_keywords = statement_keys_map.get(statement_name.lower(), [])
    
    # 2. ROBUST SEARCH: Compare every report found in the filing against your keywords
    # We look for the best match instead of just `dict.get()`
    found_file = None
    
    # Iterate through every report name found in this specific filing
    for report_name, file_name in statement_file_name_dict.items():
        clean_report_name = report_name.lower().strip()
        
        # Check if any of your known keys (e.g., "balance sheet") are inside the report name
        for key in target_keywords:
            if key in clean_report_name:
                found_file = file_name
                break # Stop checking keywords
        
        if found_file:
            break # Stop checking reports
            
    if found_file:
        statement_link = f"{base_link}/{found_file}"
    else:
        # Fallback: Print what WAS found to help debug
        # print(f"DEBUG: Available reports for {ticker}: {list(statement_file_name_dict.keys())}")
        raise ValueError(f"Could not find statement file name for {statement_name}")

    try:
        statement_response = session.get(statement_link, headers=headers)
        statement_response.raise_for_status()

        if statement_link.endswith(".xml"):
            return BeautifulSoup(statement_response.content, "lxml-xml", from_encoding="utf-8")
        else:
            return BeautifulSoup(statement_response.content, "lxml")

    except requests.RequestException as e:
        raise ValueError(f"Error fetching the statement: {e}")
#%%
def keep_numbers_and_decimals_only_in_string(mixed_string: str):
    """
    Filters a string to keep only numbers and decimal points.

    Args:
        mixed_string (str): The string containing mixed characters.

    Returns:
        str: String containing only numbers and decimal points.
    """
    num = "1234567890."
    allowed = list(filter(lambda x: x in num, mixed_string))
    # lambda x: x in num: if x is inside the string num, so True
    # filter(...): keeps only the characters that returned True
    return "".join(allowed)
#%%
def standardize_date(date: str) -> str:
    """
    Standardizes date strings by replacing abbreviations with full month names.

    Args:
        date (str): The date string to be standardized.

    Returns:
        str: The standardized date string.
    """
    for abbr, full in zip(calendar.month_abbr[1:], calendar.month_name[1:]):
        date = date.replace(abbr, full)
    return date

#%%

def get_datetime_index_dates_from_statement(soup: BeautifulSoup) -> pd.DatetimeIndex:
    """
    Extracts datetime index dates from the HTML soup object of a financial statement.

    Args:
        soup (BeautifulSoup): The BeautifulSoup object of the HTML document.

    Returns:
        pd.DatetimeIndex: A Pandas DatetimeIndex object containing the extracted dates.
    """
    table_headers = soup.find_all("th", {"class": "th"})
    # It scans the entire HTML document to find every occurrence of a "Table Header" (<th>)
    # {"class": "th"}: It tells BeautifulSoup, "Only give me <th> tags that have the CSS class attribute set to 'th'.
    dates = [str(th.div.string) for th in table_headers if th.div and th.div.string]
    dates = [standardize_date(date).replace(".", "") for date in dates]
    index_dates = pd.to_datetime(dates)
    # It takes the list of text strings (like "Dec 31 2023") and converts them into actual Timestamp objects.
    return index_dates

#%%
def extract_columns_values_and_dates_from_statement(soup):
    """
    Extracts columns, values, and dates from an HTML soup object representing a financial statement.

    Args:
        soup (BeautifulSoup): The BeautifulSoup object of the HTML document.

    Returns:
        tuple: Tuple containing columns, values_set, and date_time_index.
    """
    columns = []
    values_set = []
    date_time_index = get_datetime_index_dates_from_statement(soup)

    for table in soup.find_all("table"):
        unit_multiplier = 1
        # default multiplier of 1 if the table says "In Millions," we need to multiply raw numbers later.
        special_case = False
        # A flag to handle specific formatting exceptions.

        # Check table headers for unit multipliers and special cases
        table_header = table.find("th")
        if table_header:
            header_text = table_header.get_text()
            # Determine unit multiplier based on header text
            if "in Thousands" in header_text:
                unit_multiplier = 1
            elif "in Millions" in header_text:
                unit_multiplier = 1000
            # Check for special case scenario
            if "unless otherwise specified" in header_text:
                special_case = True

        # Process each row of the table
        for row in table.select("tr"): # Loops through every row (<tr>) in the table.
            onclick_elements = row.select("td.pl a, td.pl.custom a")
            # It looks for an anchor tag <a> inside a cell <td> with class pl (Presentation Label).
            if not onclick_elements: # In SEC filings, the row label is often a clickable link.
                continue

            # Extract column title from 'onclick' attribute
            onclick_attr = onclick_elements[0]["onclick"]
            # Extracts the JavaScript code inside the link's onclick attribute.
            column_title = onclick_attr.split("defref_")[-1].split("',")[0] # It isolates the unique tag
            # It splits at defref_ and takes the second part (us-gaap_NetIncome).
            columns.append(column_title)

            # Initialize values array with NaNs equal to the number of dates: if data is missing for a specific year.
            values = [np.nan] * len(date_time_index)

            # Process each cell in the row
            for i, cell in enumerate(row.select("td.text, td.nump, td.num")):
                # Selects data cells based on their class: nump: Positive Number. num: Negative Number. text: Text annotation (ignored)
                # enumerate: index  the date column
                if "text" in cell.get("class"):
                    continue

                # Clean and parse cell value
                value = keep_numbers_and_decimals_only_in_string(
                    cell.text.replace("$", "")
                    .replace(",", "")
                    .replace("(", "")
                    .replace(")", "")
                    .strip()
                )
                if value:
                    value = float(value)
                    # Adjust value based on special case and cell class
                    if special_case:
                        value /= 1000
                    # probably the special case is the full number, raw number (e.g., 5,000,000), 
                    # so we divide by 1000 to convert to thousands
                    else:
                        if "nump" in cell.get("class"):
                            values[i] = value * unit_multiplier
                        else:
                            values[i] = -value * unit_multiplier

            values_set.append(values)

    return columns, values_set, date_time_index
#%%

def create_dataframe_of_statement_values_columns_dates(
    values_set, columns, index_dates
) -> pd.DataFrame:
    """
    Creates a DataFrame from statement values, columns, and index dates.

    Args:
        values_set (list): List of values for each column.
        columns (list): List of column names.
        index_dates (pd.DatetimeIndex): DatetimeIndex for the DataFrame index.

    Returns:
        pd.DataFrame: DataFrame constructed from the given data.
    """
    transposed_values_set = list(zip(*values_set))
    # the (*) takes the list of lists and feeds them as separate arguments into the zip function.
    df = pd.DataFrame(transposed_values_set, columns=columns, index=index_dates)
    return df


#%%

def process_ticker_statements(ticker, accession_numbers, statement_name):
    """
    Processes a list of accession numbers for a single ticker.
    RETURNS: A DataFrame structured for Panel Data (Index=Date, Cols=Ticker+Metrics)
    """

    all_statement_frames = []
    print(f"Processing {len(accession_numbers)} filings for {ticker} (Target: {statement_name})...")

    # Iterate and Extract
    for accession_number in accession_numbers:
        df = process_one_statement(ticker, accession_number, statement_name)
        if df is not None and not df.empty:
            all_statement_frames.append(df)
    
    if not all_statement_frames:
        logging.warning(f"No valid data extracted for {ticker}.")
        return None

    try:
        # Stack data vertically (Dates on top of Dates)
        consolidated_df = pd.concat(all_statement_frames, axis=0)

        # Convert Index to Datetime
        # This will now SUCCEED because the index contains real dates, not "us-gaap..."
        if not pd.api.types.is_datetime64_any_dtype(consolidated_df.index):
            consolidated_df.index = pd.to_datetime(consolidated_df.index)

        # Sort by Date (Descending)
        consolidated_df = consolidated_df.sort_index(ascending=False)

        # Deduplicate Dates (Keep most recent filing)
        consolidated_df = consolidated_df[~consolidated_df.index.duplicated(keep='first')]

        # Add Ticker Column (Crucial for Panel Data)
        consolidated_df.insert(0, 'ticker', ticker)

        return consolidated_df

    except Exception as e:
        logging.error(f"Error merging statements for {ticker}: {e}")
        return None

#%%

# Suppress warnings
warnings.filterwarnings("ignore", category=UserWarning, module='pandas')
warnings.filterwarnings("ignore", category=FutureWarning, module='pandas')

# --- 1. HELPER: Fuzzy File Finder (Fixes FLNC "File Not Found") ---
def get_statement_file_name_fuzzy(base_url, summary_xml_content, statement_name):
    """
    Parses FilingSummary.xml and uses keywords to find the right file.
    Example: Finds 'Consolidated Balance Sheets (Unaudited)' when searching for 'balance_sheet'.
    """
    try:
        soup = BeautifulSoup(summary_xml_content, 'lxml-xml')
        reports = soup.find_all('Report')

        # Map your 'statement_name' input to search keywords
        s_name = statement_name.lower()
        if 'balance' in s_name:
            keywords = ['balance sheet', 'financial position', 'financial condition', 'assets and liabilities']
        elif 'income' in s_name:
            keywords = ['income statement', 'operations', 'comprehensive income', 'earnings', 'loss']
        elif 'cash' in s_name:
            keywords = ['cash flow', 'cash flows']
        else:
            keywords = [s_name]

        # Search through reports
        for report in reports:
            short = report.find('ShortName')
            long_n = report.find('LongName')
            if not short or not long_n: continue

            # Create a normalized string to search in
            full_title = (short.text + " " + long_n.text).lower()

            # Skip "Parenthetical" tables (metadata)
            if 'parenthetical' in full_title: continue

            # Check keywords
            for key in keywords:
                if key in full_title:
                    # Found a match! Get the filename.
                    xml = report.find('XmlFileName')
                    html = report.find('HtmlFileName')
                    if xml and xml.text: return xml.text
                    if html and html.text: return html.text
        return None
    except Exception as e:
        return None

# --- 2. HELPER: Process One Statement (Fixes "Reindexing" Crash) ---
def process_one_statement(ticker, accession_number, statement_name):
    """
    Processes a single financial statement identified by ticker, accession number, and statement name.

    Args:
        ticker (str): The stock ticker.
        accession_number (str): The SEC accession number.
        statement_name (str): Name of the financial statement.

    Returns:
        pd.DataFrame or None: DataFrame of the processed statement or None if an error occurs.
    """
    try:
        # Standardize Accession Number
        clean_acc = str(accession_number).replace('-', '')
        
        # 1. Construct URL
        # Note: Assumes 'cik_matching_ticker' is available in your main.py scope
        cik = cik_matching_ticker(ticker) 
        base_link = f"https://www.sec.gov/Archives/edgar/data/{cik}/{clean_acc}"
        
        # 2. Get Filing Summary
        r_sum = requests.get(f"{base_link}/FilingSummary.xml", headers=headers)
        if r_sum.status_code != 200: return None

        # 3. Fuzzy Find the File Name
        file_name = get_statement_file_name_fuzzy(base_link, r_sum.content, statement_name)
        if not file_name: return None

        # 4. Download and Parse Statement
        r_stmt = requests.get(f"{base_link}/{file_name}", headers=headers)
        
        # Parse with Pandas (returns a list of DFs)
        dfs = pd.read_html(r_stmt.content)
        
        for df in dfs:
            # Basic validation: Table must have data
            if len(df) > 2 and len(df.columns) > 1:
                # Set first column as Index (The line items, e.g., "Cash")
                df = df.set_index(df.columns[0])
                
                # Transpose: Rows become Dates, Columns become Metrics
                df = df.T
                
                # --- CRITICAL FIX 1: DEDUPLICATE COLUMNS ---
                # If "Other Assets" appears twice, keep only the first one.
                # This prevents the "Reindexing only valid with uniquely valued Index objects" error.
                df = df.loc[:, ~df.columns.duplicated()]
                
                return df
        return None
    except Exception:
        return None

# --- 3. HELPER: Process Ticker Loop (Aggregates one firm) ---
def process_ticker_statements(ticker, accession_numbers, statement_name):
    """
    This function iterates through a list of SEC accession numbers, fetching the specified 
    financial statement (e.g., 'balance_sheet') for each. It standardizes the index to 
    datetime objects, removes duplicate columns, and concatenates the results into a 
    single DataFrame. If multiple filings cover the same reporting date, the function
    deduplicates the index, keeping the first occurrence after sorting.

    Parameters
    ----------
    ticker : str not a list
        The stock ticker symbol of the company (e.g., 'AAPL', 'TSLA').
    accession_numbers : list of str
        A list of unique SEC accession numbers representing the specific filings to process.
    statement_name : str
        The specific financial statement to retrieve (e.g., 'balance_sheet', 'income_statement'). 
        This is passed to the underlying `process_one_statement` helper.

    Returns
    -------
    pd.DataFrame or None
        A consolidated DataFrame containing the financial data with:
            - A DatetimeIndex representing reporting dates (sorted descending).
            - A 'ticker' column inserted at the 0th position.
            - Financial data columns with duplicate columns removed.
        Returns `None` if no valid data could be retrieved from any of the provided accession numbers.
    """

    firm_dfs = []
    print(f"Processing {len(accession_numbers)} filings for {ticker}...")
    
    for acc in accession_numbers:
        df = process_one_statement(ticker, acc, statement_name)
        if df is not None and not df.empty:
            # Clean Index (Dates)
            # Handle MultiIndex / Tuple Index 
            if isinstance(df.index, pd.MultiIndex):
                # If it's a real MultiIndex, take the level that contains the date (usually the last one)
                df.index = df.index.get_level_values(-1)
            
            # If the index is a flat index of Tuples (e.g. [('12 Months', 'Date'), ...])
            elif isinstance(df.index[0], tuple):
                 df.index = [x[-1] for x in df.index]
            df.index = pd.to_datetime(df.index, errors='coerce')
            df = df[df.index.notnull()]
            
            #  RE-CHECK COLUMN DEDUPLICATION 
            df = df.loc[:, ~df.columns.duplicated()]
            firm_dfs.append(df)
            
    if not firm_dfs: return None
    
    # Combine all years for this one firm
    combined = pd.concat(firm_dfs, axis=0)
    
    # Sort and Keep Newest Filing for duplicate dates
    combined = combined.sort_index(ascending=False)
    combined = combined[~combined.index.duplicated(keep='first')]
    
    # Add Ticker Column
    combined.insert(0, 'ticker', ticker)
    return combined

# MAIN FUNCTION: The Structure You Requested
def clean_financial_value(val):
    """
    Converts accounting strings to floats.
    Examples: 
      "(10,000)" -> -10000.0
      "$ 5,000"  -> 5000.0
      "1,234"    -> 1234.0
    """
    if pd.isna(val):
        return val
    
    # Ensure it's a string to manipulate it
    val_str = str(val).strip()
    
    # Check for accounting negative format: (123)
    is_negative = False
    if '(' in val_str and ')' in val_str:
        is_negative = True
        val_str = val_str.replace('(', '').replace(')', '')
    
    # Remove junk characters
    val_str = val_str.replace('$', '').replace(',', '').strip()
    
    # Convert to float
    try:
        number = float(val_str)
        return -number if is_negative else number
    except ValueError:
        return val # Return original if it's not a number (e.g. Ticker name)

# MAIN FUNCTION 
def get_Panel_Data_for_ticker(tickers):
    """
    Retrieves, merges, and cleans Balance Sheet, Income Statement, and Cash Flow data 
    for a list of tickers into a single standardized panel DataFrame.

    Parameters
    ----------
    tickers : list of str
        List of stock ticker symbols (e.g., ['FLNC', 'STEM']).

    Returns
    -------
    pd.DataFrame or None
        A single DataFrame with all three financial statements merged by date and ticker, 
        using standardized column names. Returns None if no data is found.
    """
    
    # The three statements we always want
    statements_to_fetch = ['balance_sheet', 'income_statement', 'cash_flow']
    
    all_tickers_data = []

    for t in tickers:
        print(f"\n--- Starting process for {t} ---")
        try:
            # 1. Get Accession Numbers
            accu_data = get_filtered_filings(t, ten_k=True, just_accession_numbers=True)
            
            if accu_data is None or len(accu_data) == 0:
                print(f"No filings found for {t}")
                continue

            # Handle Series vs DataFrame output
            if isinstance(accu_data, pd.Series):
                accu_data = accu_data.drop_duplicates()
                accession_numbers = accu_data.astype(str).str.replace('-', '').tolist()
            else:
                accu_data = accu_data.drop_duplicates(subset=['accessionNumber'])
                accession_numbers = accu_data['accessionNumber'].astype(str).str.replace('-', '').tolist()

            # 2. Process ALL THREE statements for this firm
            firm_statements_dfs = []
            
            for stmt_name in statements_to_fetch:
                print(f"   Fetching {stmt_name} for {t}...")
                df = process_ticker_statements(t, accession_numbers, stmt_name)
                
                if df is not None and not df.empty:
                    # Remove 'ticker' column from the individual frames to avoid duplicates during merge
                    # (We will add it back to the combined frame later)
                    if 'ticker' in df.columns:
                        df = df.drop(columns=['ticker'])
                    firm_statements_dfs.append(df)
            
            # 3. Merge the statements for this firm (Horizontal Merge)
            if not firm_statements_dfs:
                print(f"   No data retrieved for {t}")
                continue
                
            # Start with the first dataframe (e.g., Balance Sheet)
            firm_combined_df = firm_statements_dfs[0]
            
            # Merge the others (Income, Cash Flow) into it based on Date (Index)
            for other_df in firm_statements_dfs[1:]:
                # 'outer' join ensures we keep dates that might exist in one but not the other
                firm_combined_df = firm_combined_df.join(other_df, how='outer', rsuffix='_dup')
            
            # Remove duplicate columns if any resulted from the join
            firm_combined_df = firm_combined_df.loc[:, ~firm_combined_df.columns.str.endswith('_dup')]
            
            # Add Ticker back
            firm_combined_df.insert(0, 'ticker', t)
            
            all_tickers_data.append(firm_combined_df)
                
        except Exception as e:
            print(f"Skipping {t} due to error: {e}")
            continue

    # 4. Final Concatenation (Vertical Stack of all firms)
    if not all_tickers_data:
        print("No data retrieved.")
        return None

    print(f"\nConstructing Master Panel Data from {len(all_tickers_data)} firms...")
    panel_df = pd.concat(all_tickers_data, axis=0)
    
    panel_df.index.name = 'Date'
    
    if 'ticker' in panel_df.columns:
        panel_df = panel_df.sort_values(by=['ticker', 'Date'], ascending=[True, False])
    else:
        panel_df = panel_df.sort_index(ascending=False)

    # 5. Map Columns (Consolidate names)
    df_clean = panel_df.copy()
    for original_col, standard_col in column_map.items():
        if original_col in df_clean.columns:
            if standard_col not in df_clean.columns:
                df_clean[standard_col] = np.nan
            df_clean[standard_col] = df_clean[standard_col].fillna(df_clean[original_col])
    
    keep_cols = ['ticker'] + list(set(column_map.values()))
    final_cols = [c for c in keep_cols if c in df_clean.columns]
    
    final_df = df_clean[final_cols]

    # 6. Clean Numeric Values
    print("Cleaning financial formats (brackets, commas, $)...")
    for col in final_df.columns:
        if col != 'ticker':
            final_df[col] = final_df[col].apply(clean_financial_value)
            
    return final_df

#%%
tickers = ["FLNC", "STEM", "EOSE", "GWH", "NRGV", "NEOV", "KULR"]
