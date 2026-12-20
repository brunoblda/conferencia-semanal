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


class PiReservaClassifier:
    def __init__(self, diagnostico: DiagnosticoClassifier, diagnosticar: bool = False):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.PLANO_INTERNO_RESERVA

    def executar(self, data: pd.DataFrame) -> dict:
        acao_pattern = r"(^[0-9]{2}\.[0-9]{3}\.[0-9]{4}\.[A-Z0-9]{4}\.[0-9]{2})"
        PO_pattern = r"(^PO [A-Z0-9]{4}) - "
        PTRES_pattern = r"\b([0-9]{6})\b"
        elemento_pattern = r"([0-9]\.[0-9]\.[0-9]{2}\.[0-9]{2}\.00)"

        patterns = {
            "acao": acao_pattern,
            "PO": PO_pattern,
            "PTRES": PTRES_pattern,
            "elemento": elemento_pattern,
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
        current_elemento = None

        for indice, row in data.iterrows():
            if pd.notna(row["acao"]) or pd.notna(row["PO"]):
                current_ptres = None
                current_elemento = None

            if pd.notna(row["PTRES"]):
                current_ptres = self._registrar_ptres(qdd, data, indice, row)
                current_elemento = None

            if pd.notna(row["elemento"]) and current_ptres is not None:
                current_elemento = self._registrar_elemento(current_ptres, indice, row)
                continue

            texto = row[0]
            valor = row[1]

            if (
                pd.notna(valor)
                and current_elemento is not None
                and isinstance(texto, str)
                and texto.strip()
            ):
                self._registrar_item(current_elemento, indice, row)

        return qdd

    def _registrar_ptres(
        self, qdd: dict, data: pd.DataFrame, indice: int, row: pd.Series
    ):
        proximo_indice = indice + 1
        indice_anterior = indice - 1
        texto = row[0]
        codigo = row["PTRES"]
        nome = None
        if pd.notna(row[1]):
            valor = row[1]
        elif pd.notna(data.at[indice_anterior, 1]):
            valor = data.at[indice_anterior, 1]
        elif pd.notna(data.at[proximo_indice, 1]):
            valor = data.at[proximo_indice, 1]
        else:
            raise ValueError(
                f"PTRES {codigo} sem valor na linha {indice} e nas linhas vizinhas."
            )

        if pd.notna(row["PO"]):
            match = re.search(r"^(.*)\s+-\s+\d+$", texto)
            if match:
                nome = match.group(1)

        elif pd.notna(row["acao"]):
            nome_raw = data.at[proximo_indice, 0]
            match = re.search(r"^(.*)\s+-\s+.+$", nome_raw)
            if match:
                nome = nome_raw
            else:
                nome = nome_raw + " " + data.at[proximo_indice + 1, 0]

        elif pd.notna(data.at[indice_anterior, "PO"]):
            nome_raw = data.at[indice_anterior, 0] + " " + texto
            match = re.search(r"^(.*)\s+-\s+\d+$", nome_raw)
            if match:
                nome = match.group(1)

        ptres = {**self._registro_ptres(indice, valor, nome), "elementos": []}
        qdd[codigo] = ptres

        return ptres

    def _registrar_elemento(self, ptres: dict, indice: int, row: pd.Series):
        valor = row[1]
        elemento = {**self._registro(indice, valor), "itens": []}
        ptres["elementos"].append({row["elemento"]: elemento})

        return elemento

    def _registrar_item(self, elemento: dict, indice: int, row: pd.Series):
        valor = row[1]
        item = {**self._registro(indice, valor)}
        elemento["itens"].append({row[0]: item})

    @staticmethod
    def _registro(indice: int, valor: Decimal | None) -> dict:
        return {
            "indices": [indice],
            "valor": Decimal(valor) if pd.notna(valor) else Decimal("0"),
        }

    @staticmethod
    def _registro_ptres(indice: int, valor: Decimal | None, nome: str) -> dict:
        return {
            "indices": [indice],
            "valor": Decimal(valor) if pd.notna(valor) else Decimal("0"),
            "nome": nome,
        }
