import pandas as pd
from pathlib import Path

def _load_base(path:str | Path, required_columns: list[str]) -> pd.DataFrame:
    """Load a CSV file and perform validation and common preprocessing.

    Reads the CSV, verifies that all required columns are present, selects
    only those columns, and converts the ``datetime`` column to ``datetime64``
    dtype if it exists.

    Args:
        path: Path to the CSV file. Accepts either a string or a
            ``pathlib.Path`` object.
        required_columns: List of column names that must be present in the
            CSV. The returned DataFrame will contain only these columns.

    Returns:
        A DataFrame containing the requested columns, with ``datetime``
        parsed if present. Invalid datetime values are coerced to ``NaT``
        and a warning is printed indicating how many were affected.

    Raises:
        FileNotFoundError: If the file at ``path`` does not exist.
        ValueError: If the CSV is missing any of the required columns.

    Note:
        This is a private helper intended to be called by the public
        ``load_matches`` and ``load_maps`` functions. It does not apply
        domain-specific filtering or deduplication.
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")

    df = pd.read_csv(path, low_memory=False)

    missing_columns = [col for col in required_columns if col not in df.columns]

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    df = df[required_columns]

    if 'datetime' in df.columns:
        df['datetime'] = pd.to_datetime(df['datetime'], errors='coerce')
        n_invalid = df['datetime'].isna().sum()
        if n_invalid:
            print(f"Warning: {n_invalid} invalid datetime values coerced to NaT")
    
    if 'bestOf' in df.columns:
        df['bestOf'] = df['bestOf'].astype(str).str.split('.').str[0] # Transforma em string e remove o ".0" do final
    return df

def load_matches(path:str | Path, required_columns: list[str]) -> pd.DataFrame:
    """Load match-level summary data from a CSV file.

    Reads raw CS2 data and returns one row per match, filtering to keep only
    series-summary rows (``is_total == True``). Normalizes team and tournament
    names to title-case and deduplicates by ``match_id``.

    Args:
        path: Path to the CSV file containing raw match data.
        required_columns: List of columns to load. Must include at minimum
            ``match_id``, ``is_total``, ``datetime``, ``tournament``,
            ``team1``, and ``team2``.

    Returns:
        A DataFrame with one row per unique match. String columns
        (``tournament``, ``team1``, ``team2``) are stripped and title-cased;
        ``datetime`` is parsed to ``datetime64``.

    Raises:
        FileNotFoundError: If the file at ``path`` does not exist.
        ValueError: If any required column is missing from the CSV.

    Example:
        >>> cols = ['match_id', 'tournament', 'datetime', 'bestOf',
        ...         'team1', 'team2', 'score1_match', 'score2_match',
        ...         'team1_win', 'is_total']
        >>> df = load_matches("data/raw/cs2_tier1_games.csv", cols)
        Successfully loaded 1,234 rows | 1,234 unique matches | ...
    """
    df = _load_base(path, required_columns)
    df = df.copy()

    string_cols = ['tournament', 'team1', 'team2']
    df = _normalize_strings(df, cols=string_cols)
    df = df[df['is_total']] # Filtra somente as linhas que correspondem ao resumo da partida
    
    before = len(df)
    df = df.drop_duplicates(subset=['match_id'])
    after = len(df)

    removed = before - after
    if removed:
        print(f"Warning: {removed} duplicated match_id rows removed")
    print(f"Successfully loaded {len(df):,} rows | {df['match_id'].nunique()} unique matches | {df['datetime'].min()} -> {df['datetime'].max()}")
    return df

def load_maps(path:str | Path, required_columns) -> pd.DataFrame:
    """Load map-level data from a CSV file.

    Reads raw CS2 data and returns one row per map played, filtering out
    series-summary rows (keeping only ``is_total == False``). Normalizes
    string columns to title-case and deduplicates by the composite key
    ``(match_id, game_id)``.

    Args:
        path: Path to the CSV file containing raw match data.
        required_columns: List of columns to load. Must include at minimum
            ``match_id``, ``game_id``, ``is_total``, ``datetime``,
            ``map_name``, ``tournament``, ``team1``, and ``team2``.

    Returns:
        A DataFrame with one row per map played across all matches. String
        columns (``map_name``, ``tournament``, ``team1``, ``team2``) are
        stripped and title-cased; ``datetime`` is parsed to ``datetime64``.

    Raises:
        FileNotFoundError: If the file at ``path`` does not exist.
        ValueError: If any required column is missing from the CSV.

    Example:
        >>> cols = ['match_id', 'game_id', 'map_id', 'map_name',
        ...         'tournament', 'datetime', 'team1', 'team2',
        ...         'score1_game', 'score2_game', 'is_total']
        >>> df = load_maps("data/raw/cs2_tier1_games.csv", cols)
        Successfully loaded 3,456 rows | 1,234 unique matches | ...
    """
    df = _load_base(path, required_columns)
    df = df.copy()
    string_cols = ['map_name', 'tournament', 'team1', 'team2'] 
    df = _normalize_strings(df, cols=string_cols)
    df = df[~df['is_total']]
    
    before = len(df)
    df = df.drop_duplicates(subset=['match_id', 'game_id'])
    after = len(df)
    
    removed = before - after
    
    if removed:
        print(f"Warning: {removed} duplicated match_id and game_id rows removed")
    print(f"Successfully loaded {len(df):,} rows | {df['match_id'].nunique()} unique matches | {df['datetime'].min()} -> {df['datetime'].max()}")
    return df

def load_players(path:str | Path, required_columns) -> pd.DataFrame:
    """_summary_

    Args:
        path (str | Path): _description_
        required_columns (_type_): _description_

    Returns:
        pd.DataFrame: _description_
    """    
    lista_ = []
    stats = ["kills", "deaths", "assists", "adr", "kast", "kddiff"]


    df = _load_base(path, required_columns)
    df = df[~(df['is_total'])] # Removes the rows corresponding to the matches, keeping only the maps

    for i in range(1, 3):
        for n in range(1, 6):
            cols = ["match_id", "game_id", "is_total", f"team{i}", f"team{i}_id",
            f"team{i}_player{n}", f"team{i}_player{n}_id"] \
            + [f"team{i}_player{n}_{s}" for s in stats]
            df_player = df[cols].copy()
            column_mapper = {
                f"team{i}_player{n}": "player_name",
                f"team{i}_player{n}_id": "player_id",
                f"team{i}": "team",
                f"team{i}_id": "team_id",
                **{f"team{i}_player{n}_{s}": s for s in stats}}
            df_player = df_player.rename(columns=column_mapper)
            lista_.append(df_player)

    return pd.concat(lista_, ignore_index=True)
def _normalize_strings(df:pd.DataFrame, cols:list[str]) -> pd.DataFrame:
    """Strip whitespace and apply title-case to string columns.

    Args:
        df: DataFrame to modify.
        cols: List of column names to normalize. Columns are expected to
            contain string data (or values coercible to strings).

    Returns:
        The DataFrame with the specified columns normalized in place.

    Note:
        This function modifies the input DataFrame in place and also returns
        it for convenience. To preserve the original, pass a ``.copy()``.
    """
    df[cols] = df[cols].apply(lambda c: c.str.strip())
    return df