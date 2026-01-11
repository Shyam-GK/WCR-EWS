
import nltk
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import pandas as pd

nltk.download('vader_lexicon', quiet=True)

analyzer = SentimentIntensityAnalyzer()

def analyze_sentiment(df):
    def get_sentiment(text):
        scores = analyzer.polarity_scores(text)
        compound = scores['compound']
        label = 'Positive' if compound > 0.05 else 'Negative' if compound < -0.05 else 'Neutral'
        return compound, label
    
    df[['sentiment_score', 'sentiment_label']] = df['title'].apply(lambda x: pd.Series(get_sentiment(x)))
    return df