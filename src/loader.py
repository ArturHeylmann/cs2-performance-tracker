import pandas as pd
from pathlib import Path

def load_matches(path:str | Path) -> pd.DataFrame:
    '''
    Read the csv file, filtering only the lines with the resume per map 
    '''
    REQUIRED_COLUMNS = ['match_id', 'tournament', 'datetime', 'bestOf',
                        'team1', 'team2','score1_match', 'score2_match',
                        'team1_win']
    CONVERTERS_DICT = {'match_id': str, 'tournament': str, 'bestOf':str,
                        'team1': str, 'team2': str,'score1_match': int, 'score2_match': int,
                        'team1_win': int}
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")
    
    df = pd.read_csv(path, converters=CONVERTERS_DICT)

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    df = df[REQUIRED_COLUMNS]
    
    print(f"Successfully loaded {len(df):,} | {df['match_id'].nunique()} matches | {df['datetime'].min()} -> {df['datetime'].max()}")
    return df