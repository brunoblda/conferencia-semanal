import re
from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.regex_extraction import (
    data_regex_application,
)
from conferencia_semanal.application.dto.tipo_tabela import TipoTabela


class SeofReservaClassifier:
    def __init__(self, diagnostico: DiagnosticoClassifier, diagnosticar: bool = False):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.SEOF_RESERVA

    def executar(self, data: pd.DataFrame) -> dict:
        # A natureza da despesa aparece no fim da descrição de cada item.
        natureza = r"[0-9]\.[0-9]\.[0-9]{2}\.[0-9]{2}\.0{1,2}"
        patterns = {
            "despesas_correntes": r"(?i)^\s*(Despesas?\s+Correntes?)\s*$",
            "elemento": rf"(?<=\s)({natureza})\s*$",
            "item": rf"^\s*(\S.*?)\s+{natureza}\s*$",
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
        current_elemento = None

        for indice, row in data.iterrows():
            if pd.notna(row["despesas_correntes"]):
                current_ptres = self._registrar_ptres(qdd, data, indice)
                current_elemento = None

            if pd.notna(row["elemento"]) and current_ptres is not None:
                current_elemento = self._registrar_elemento(current_ptres, indice, row)

            if pd.notna(row["item"]) and current_elemento is not None:
                self._registrar_item(current_elemento, indice, row)

        return qdd

    def _registrar_ptres(self, qdd: dict, data: pd.DataFrame, indice: int):
        valor = Decimal("0")
        texto = None
        penultimo_indice = indice - 2
        ultimo_indice = indice - 1
        upper_pattern = r"^[A-ZÀ-ÖØ-Þ0-9\s._-]+$"

        for indice_anterior in (ultimo_indice, penultimo_indice):
            if indice_anterior not in data.index:
                continue
            texto_anterior = data.at[indice_anterior, 0]
            valor_anterior = data.at[indice_anterior, 1]
            if not isinstance(texto_anterior, str) or not isinstance(
                valor_anterior, Decimal
            ):
                continue
            texto_anterior = texto_anterior.strip()
            if re.fullmatch(upper_pattern, texto_anterior):
                texto = texto_anterior
                valor = valor_anterior
                break

        ptres = {**self._registro(indice, valor), "elementos": []}
        qdd[texto] = ptres
        return ptres

    def _registrar_elemento(self, ptres: dict, indice: int, row: pd.Series) -> dict:
        codigo = row["elemento"]
        if codigo.endswith(".0"):
            codigo += "0"

        valor = Decimal(row[1]) if pd.notna(row[1]) else Decimal("0")
        registro = self._registro(indice, valor)

        for elemento_dict in ptres["elementos"]:
            if codigo in elemento_dict:
                elemento_dict[codigo]["valor"] += valor
                elemento = elemento_dict[codigo]
                return elemento

        elemento = {**registro, "itens": []}
        ptres["elementos"].append({codigo: elemento})

        return elemento

    def _registrar_item(self, elemento: dict, indice: int, row: pd.Series):
        valor = row[1] if pd.notna(row[1]) else Decimal("0")
        item = self._registro(indice, valor)
        elemento["itens"].append({row["item"]: item})

    @staticmethod
    def _registro(indice: int, valor: Decimal | None) -> dict:
        return {
            "indices": [indice],
            "valor": Decimal(valor) if pd.notna(valor) else Decimal("0"),
        }
