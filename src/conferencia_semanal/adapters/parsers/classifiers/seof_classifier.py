from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.regex_extraction import (
    data_regex_application,
)
from conferencia_semanal.application.dto.tipo_tabela import TipoTabela


class SeofClassifier:
    def __init__(self, diagnostico: DiagnosticoClassifier, diagnosticar: bool = False):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.SEOF

    def executar(self, data: pd.DataFrame) -> dict:
        # No SEOF, PTRES e elementos têm seis dígitos. Elementos começam por 3 ou 4.
        patterns = {
            "ptres": r"^(?![34])([0-9]{6}) - ",
            "pi": r"^(?![0-9]{6} - )(?=.{1,11} - )([A-Z0-9]+(?:[- ][A-Z0-9]+)*) - ",
            "elemento": r"^([34][0-9]{5}) - ",
            "item": r"^([0-9]{2}\.[0-9]{2}\.[0-9]{2})(?![0-9.])",
        }

        data_regex_applied = data_regex_application(data, patterns)
        qdd = self._QDD_dict(data_regex_applied)

        if self.diagnosticar:
            self.diagnostico.executar_regex(data_regex_applied, self.tipo)
            self.diagnostico.executar_dict(qdd, self.tipo)

        return qdd

    def _QDD_dict(self, data: pd.DataFrame) -> dict:
        qdd = {}
        current_ptres = None
        current_pi = None
        current_elemento = None

        for indice, row in data.iterrows():
            if pd.notna(row["ptres"]):
                current_ptres = self._registrar_ptres(qdd, indice, row)
                current_pi = current_elemento = None
            if pd.notna(row["pi"]) and current_ptres is not None:
                current_pi = self._registrar_pi(current_ptres, indice, row)
                current_elemento = None
            if pd.notna(row["elemento"]) and current_pi is not None:
                current_elemento = self._registrar_elemento(current_pi, indice, row)
            if pd.notna(row["item"]) and current_elemento is not None:
                self._registrar_item(current_elemento, indice, row)

        return qdd

    def _registrar_ptres(self, qdd: dict, indice: int, row: pd.Series) -> dict:
        ptres = {**self._registro(indice, row[1]), "PIs": []}
        qdd[row["ptres"]] = ptres
        return ptres

    def _registrar_pi(self, ptres: dict, indice: int, row: pd.Series) -> dict:
        pi = {**self._registro(indice, row[1]), "elementos": []}
        ptres["PIs"].append({row["pi"]: pi})
        return pi

    def _registrar_elemento(self, pi: dict, indice: int, row: pd.Series) -> dict:
        elemento = {**self._registro(indice, row[1]), "itens": []}
        pi["elementos"].append({row["elemento"]: elemento})
        return elemento

    def _registrar_item(self, elemento: dict, indice: int, row: pd.Series) -> None:
        valor = Decimal(row[1]) if pd.notna(row[1]) else Decimal("0")

        if row["item"] in [
            list(item_dict.keys())[0] for item_dict in elemento["itens"]
        ]:
            for item_dict in elemento["itens"]:
                if row["item"] in item_dict:
                    item_dict[row["item"]]["indices"].append(indice)
                    item_dict[row["item"]]["valor"] += valor

        else:
            item = self._registro(indice, valor)
            elemento["itens"].append({row["item"]: item})

    @staticmethod
    def _registro(indice: int, valor: Decimal | None) -> dict:
        return {
            "indices": [indice],
            "valor": Decimal(valor) if pd.notna(valor) else Decimal("0"),
        }
