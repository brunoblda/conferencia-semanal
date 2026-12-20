from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.regex_extraction import (
    data_regex_application_siafi,
)
from conferencia_semanal.application.dto.tipo_tabela import TipoTabela


class SiafiReservaClassifier:
    def __init__(self, diagnostico: DiagnosticoClassifier, diagnosticar: bool):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.SIAFI_RESERVA

    def executar(self, dados: pd.DataFrame) -> dict:

        PTRES_pattern = r"([0-9]{6})"
        menos_8_pattern = r"^(-8)$"
        elemento_pattern = r"^([0-9]{6})"
        total_pattern = r"(Total)"
        patterns = {
            "PTRES": (0, PTRES_pattern),
            "menos_8": (1, menos_8_pattern),
            "elemento": (2, elemento_pattern),
            "total": (2, total_pattern),
        }

        data_regex_applied = data_regex_application_siafi(dados, patterns)
        qdd_dict = self._QDD_dict(data_regex_applied)

        if self.diagnosticar:
            self.diagnostico.executar_regex(data_regex_applied, self.tipo)
            self.diagnostico.executar_dict(qdd_dict, self.tipo)

        return qdd_dict

    def _QDD_dict(self, data: pd.DataFrame) -> dict:

        qdd = {}
        current_ptres = None

        for indice, row in data.iterrows():
            if pd.notna(row["PTRES"]):
                if pd.notna(row["menos_8"]):
                    current_ptres = self._registrar_ptres(qdd, indice, row)
                else:
                    current_ptres = None

            if pd.notna(row["elemento"]) and current_ptres is not None:
                self._registrar_elemento(current_ptres, indice, row)

            if pd.notna(row["total"]) and current_ptres is not None:
                self._registrar_total_ptres(current_ptres, indice, row)

        return qdd

    def _registrar_ptres(self, qdd: dict, indice: int, row: pd.Series):
        valor = Decimal("0")
        ptres = {**self._registro(indice, valor), "elementos": []}
        qdd[row["PTRES"]] = ptres
        return ptres

    def _registrar_elemento(self, current_ptres: dict, indice: int, row: pd.Series):
        valor = row[3] if pd.notna(row[3]) else Decimal("0")
        elemento = {**self._registro(indice, valor)}
        current_ptres["elementos"].append({row["elemento"]: elemento})

    def _registrar_total_ptres(self, current_ptres: dict, indice: int, row: pd.Series):
        valor_total = row[3] if pd.notna(row[3]) else Decimal("0")
        current_ptres["valor"] = valor_total

    @staticmethod
    def _registro(indice: int, valor: Decimal | None) -> dict:
        return {
            "indices": [indice],
            "valor": Decimal(valor) if pd.notna(valor) else Decimal("0"),
        }
