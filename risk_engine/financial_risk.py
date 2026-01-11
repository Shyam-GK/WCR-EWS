
import pandas as pd

def compute_financial_risks(df):
    df['debt_risk'] = df['debt_to_equity'].apply(lambda x: 'High' if x > 2 else 'Medium' if x > 1 else 'Low')
    df['coverage_risk'] = df['interest_coverage'].apply(lambda x: 'Low' if x < 1.5 else 'Medium' if x < 3 else 'High')
    df['growth_risk'] = df['revenue_growth'].apply(lambda x: 'Negative' if x < 0 else 'Stable' if x < 5 else 'Positive')
    return df