from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.regex_extraction import (
    data_regex_application_siafi,
)
from conferencia_semanal.application.dto.tipo_tabela import TipoTabela


class SiafiClassifier:
    def __init__(self, diagnostico: DiagnosticoClassifier, diagnosticar: bool = False):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.SIAFI

    def executar(self, data: pd.DataFrame) -> dict:
        PTRES_pattern = r"([0-9]{6})"
        pi_pattern = r"^(?=.{1,11}$)([A-Z0-9]+(?:[- ][A-Z0-9]+)*)$"
        elemento_pattern = r"(^[0-9]{6})"
        total_pattern = r"(Total)"
        patterns = {
            "PTRES": (0, PTRES_pattern),
            "pi": (1, pi_pattern),
            "elemento": (2, elemento_pattern),
            "total": (2, total_pattern),
        }

        data_regex_applied = data_regex_application_siafi(data, patterns)

        qdd_dict = self._QDD_dict(data_regex_applied)

        if self.diagnosticar:
            self.diagnostico.executar_regex(data_regex_applied, self.tipo)
            self.diagnostico.executar_dict(qdd_dict, self.tipo)

        return qdd_dict

    def _QDD_dict(self, data: pd.DataFrame) -> dict:

        qdd = {}
        current_ptres = None
        current_pi = None

        for indice, row in data.iterrows():
            if pd.notna(row["PTRES"]) and pd.notna(row["pi"]):
                current_ptres = self._registrar_ptres(qdd, indice, row)
                current_pi = None

            if pd.notna(row["pi"]) and current_ptres is not None:
                current_pi = self._registrar_pi(current_ptres, indice, row)

            if (
                pd.notna(row["total"])
                and current_pi is not None
                and current_ptres is not None
            ):
                self._registrar_total_pi(current_ptres, current_pi, indice, row)

            if pd.notna(row["elemento"]) and current_pi is not None:
                self._registrar_elemento(current_pi, indice, row)

        return qdd

    def _registrar_ptres(self, qdd: dict, indice: int, row: pd.Series) -> dict:
        if row["PTRES"] in qdd:
            ptres = qdd[row["PTRES"]]
            ptres["indices"].append(indice)
        else:
            valor = Decimal("0")
            ptres = {**self._registro(indice, valor), "PIs": []}
            qdd[row["PTRES"]] = ptres

        return ptres

    def _registrar_pi(self, current_ptres: dict, indice: int, row: pd.Series) -> dict:
        if row["pi"] in [list(pi_dict.keys())[0] for pi_dict in current_ptres["PIs"]]:
            for pi_dict in current_ptres["PIs"]:
                if row["pi"] in pi_dict:
                    pi_dict[row["pi"]]["indices"].append(indice)
                    return pi_dict[row["pi"]]
        else:
            valor = Decimal("0")
            pi = {**self._registro(indice, valor), "elementos": []}
            current_ptres["PIs"].append({row["pi"]: pi})

            return pi

    def _registrar_total_pi(
        self, current_ptres: dict, current_pi: dict, indice: int, row: pd.Series
    ) -> None:
        valor_pi = Decimal(row[3]) if pd.notna(row[3]) else Decimal("0")
        current_pi["valor"] = valor_pi

        current_ptres["valor"] += valor_pi

    def _registrar_elemento(self, current_pi: dict, indice: int, row: pd.Series):
        valor = row[3] if pd.notna(row[3]) else Decimal("0")
        elemento = {**self._registro(indice, valor)}
        current_pi["elementos"].append({row["elemento"]: elemento})

    @staticmethod
    def _registro(indice: int, valor: Decimal | None) -> dict:
        return {
            "indices": [indice],
            "valor": Decimal(valor) if pd.notna(valor) else Decimal("0"),
        }
