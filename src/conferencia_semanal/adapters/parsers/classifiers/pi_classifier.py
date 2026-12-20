import pandas as pd
from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import DiagnosticoClassifier

from decimal import Decimal

from conferencia_semanal.application.dto.tipo_tabela import TipoTabela
from conferencia_semanal.adapters.parsers.classifiers.regex_extraction import data_regex_application


class PiClassifier:
    def __init__(
        self, diagnostico: DiagnosticoClassifier, diagnosticar: bool = False
    ):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.PLANO_INTERNO

    def executar(self, data: pd.DataFrame) -> dict:
        PTRES_pattern = r"([0-9]{6})"
        pi_pattern = r"^(?!PO)(?=.{1,11} - )([A-Z0-9]+(?:[- ][A-Z0-9]+)*) - "
        elemento_pattern = r"([0-9]\.[0-9]\.[0-9]{2}\.[0-9]{2}\.00)"
        item_pattern = r"(^[0-9]{2}\.[0-9]{2}\.[0-9]{2})"
        patterns = {
            "PTRES": PTRES_pattern,
            "pi": pi_pattern,
            "elemento": elemento_pattern,
            "item": item_pattern
        }

        data_regex_applied = data_regex_application(data, patterns)

        qdd_dict = self._QDD_dict(data_regex_applied)

        if self.diagnosticar:
            self.diagnostico.executar_regex(data_regex_applied, self.tipo)
            self.diagnostico.executar_dict(qdd_dict, self.tipo)

        return qdd_dict

    def _QDD_dict(self, data: pd.DataFrame) -> dict:

        qdd = {}
        current_ptres = None
        current_pi = None
        current_elemento = None

        for indice, row in data.iterrows():
            if pd.notna(row["PTRES"]):
                current_ptres = self._registrar_ptres(qdd, data, indice, row)
                current_pi = current_elemento = None

            if pd.notna(row["pi"]) and current_ptres is not None:
                current_pi = self._registrar_pi(current_ptres, indice, row)
                current_elemento = None

            if pd.notna(row["elemento"]) and current_pi is not None:
                current_elemento = self._registrar_elemento(current_pi, indice, row)

            if pd.notna(row["item"]) and current_elemento is not None:
                self._registrar_item(current_elemento, indice, row)

        return qdd

    def _registrar_ptres(self, qdd: dict, data: pd.DataFrame, indice: int, row: pd.Series):
        valor = row[1]
        proximo_indice = indice + 1
        indice_anterior = indice - 1

        for indice_vizinho in (proximo_indice, indice_anterior):
            if pd.notna(valor):
                break
            if indice_vizinho in data.index:
                valor = data.at[indice_vizinho, 1]

        ptres = {**self._registro(indice, valor), "PIs": []}
        qdd[row["PTRES"]] = ptres

        return ptres

    def _registrar_pi(self, ptres: dict, indice: int, row: pd.Series):
        valor = row[1] if pd.notna(row[1]) else Decimal("0")
        pi = {**self._registro(indice, valor), "elementos": []}
        ptres["PIs"].append({row["pi"]: pi})

        return pi

    def _registrar_elemento(self, pi: dict, indice: int, row: pd.Series):
        valor = row[1] if pd.notna(row[1]) else Decimal("0")
        elemento = {**self._registro(indice, valor), "itens": []}
        pi["elementos"].append({row["elemento"]: elemento})

        return elemento

    def _registrar_item(self, elemento: dict, indice: int, row: pd.Series):
        valor = row[1] if pd.notna(row[1]) else Decimal("0")

        item = {**self._registro(indice, valor)}
        elemento["itens"].append({row["item"]: item})

    @staticmethod
    def _registro(indice: int, valor: Decimal|None) -> dict:
         return {
            "indices": [indice],
            "valor": Decimal(valor) if pd.notna(valor) else Decimal("0")
        }
