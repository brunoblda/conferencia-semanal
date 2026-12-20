from pathlib import Path
from decimal import Decimal

import pandas as pd
import json

from conferencia_semanal.application.dto.tipo_tabela import TipoTabela


class DiagnosticoClassifier:
    def __init__(self, path_diagnostico: Path) -> None:
        self.path_diagnostico = path_diagnostico

    def executar_regex(self, dados: pd.DataFrame, tipo_tabela: TipoTabela) -> None:
        path_arquivo = self.path_diagnostico / f"dados-regex-{tipo_tabela}.csv"
        path_arquivo.parent.mkdir(parents=True, exist_ok=True)
        dados.to_csv(path_arquivo, index=False)

    def executar_dict(self, qdd: dict, tipo_tabela: TipoTabela) -> None:
        with open(self.path_diagnostico / f"dados-dict-{tipo_tabela}.json", "w", encoding="utf-8") as arquivo:
            json.dump(qdd, arquivo, ensure_ascii=False, indent=2, default=self._serializar_valor)

    def _serializar_valor(self, valor: object) -> str:
        if isinstance(valor, Decimal):
            return str(valor)
        return str(valor) if valor is not None else ""

