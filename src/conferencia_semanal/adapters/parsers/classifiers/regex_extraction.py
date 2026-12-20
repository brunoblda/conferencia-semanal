import re

import pandas as pd


def data_regex_application(data: pd.DataFrame, patterns: dict) -> pd.DataFrame:
    data_copy = data.copy()
    for index, row in data_copy.iterrows():
        valores = _search_patterns_in_cell(row.iloc[0], patterns)
        data_copy.loc[index, list(valores.keys())] = list(valores.values())
    return data_copy


def _search_patterns_in_cell(celula: object, patterns: dict) -> dict:
    if not isinstance(celula, str):
        return dict.fromkeys(patterns)

    result = {}
    for key, pattern in patterns.items():
        match_pattern = re.search(pattern, celula)
        result[key] = str(match_pattern.group(1)) if match_pattern else None

    return result


def data_regex_application_siafi(data: pd.DataFrame, patterns: dict) -> pd.DataFrame:
    data_copy = data.copy()
    for index, row in data_copy.iterrows():
        for key, (col_index, pattern) in patterns.items():
            celula = row.iloc[col_index]
            if not isinstance(celula, str):
                data_copy.loc[index, key] = None
                continue

            match_pattern = re.search(pattern, celula)
            data_copy.loc[index, key] = (
                str(match_pattern.group(1)) if match_pattern else None
            )

    return data_copy
