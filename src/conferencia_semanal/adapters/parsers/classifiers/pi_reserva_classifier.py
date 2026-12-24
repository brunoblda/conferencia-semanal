import re
from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.regex_extraction import (
    data_regex_application,
)
from conferencia_semanal.application.dto.qdd_extraido_dto import (
    ElementoExtraidoDTO,
    ItemExtraidoDTO,
    PtresReservaExtraidoDTO,
    QDDReservaExtraidoDTO,
)
from conferencia_semanal.application.dto.tipo_tabela import TipoTabela
from conferencia_semanal.domain.value_objects.codigo_natureza_despesa import (
    CodigoNaturezaDespesa,
)


class PiReservaClassifier:
    def __init__(self, diagnostico: DiagnosticoClassifier, diagnosticar: bool = False):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.PLANO_INTERNO_RESERVA

    def executar(self, data: pd.DataFrame) -> QDDReservaExtraidoDTO:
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

        qdd = self._montar_qdd(data_regex_applied)

        if self.diagnosticar:
            self.diagnostico.executar_regex(data_regex_applied, self.tipo)
            self.diagnostico.executar_dict(qdd, self.tipo)

        return qdd

    def _montar_qdd(self, data: pd.DataFrame) -> QDDReservaExtraidoDTO:
        qdd = QDDReservaExtraidoDTO()
        current_ptres: PtresReservaExtraidoDTO | None = None
        current_elemento: ElementoExtraidoDTO | None = None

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
        self,
        qdd: QDDReservaExtraidoDTO,
        data: pd.DataFrame,
        indice: int,
        row: pd.Series,
    ) -> PtresReservaExtraidoDTO:
        codigo = row["PTRES"]
        valor = row[1]

        for indice_vizinho in (indice - 1, indice + 1):
            if pd.notna(valor):
                break
            if indice_vizinho in data.index:
                valor = data.at[indice_vizinho, 1]

        if pd.isna(valor):
            raise ValueError(
                f"PTRES {codigo} sem valor na linha {indice} e nas linhas vizinhas."
            )

        ptres = PtresReservaExtraidoDTO(
            codigo=codigo,
            valor=self._converter_valor(valor),
            indices=[indice],
            nome=self._extrair_nome_ptres(data, indice, row),
        )
        qdd.ptres[ptres.codigo] = ptres

        return ptres

    @staticmethod
    def _extrair_nome_ptres(
        data: pd.DataFrame, indice: int, row: pd.Series
    ) -> str | None:
        indice_anterior = indice - 1
        proximo_indice = indice + 1

        if pd.notna(row["PO"]):
            nome_raw = row[0]
        elif pd.notna(row["acao"]):
            if proximo_indice not in data.index:
                return None
            nome = data.at[proximo_indice, 0]
            if not isinstance(nome, str):
                return None
            if (
                not re.search(r"^(.*)\s+-\s+.+$", nome)
                and proximo_indice + 1 in data.index
            ):
                continuacao = data.at[proximo_indice + 1, 0]
                if isinstance(continuacao, str):
                    nome = f"{nome} {continuacao}"
            return nome
        elif indice_anterior in data.index and pd.notna(data.at[indice_anterior, "PO"]):
            nome_raw = f"{data.at[indice_anterior, 0]} {row[0]}"
        else:
            return None

        match = re.search(r"^(.*)\s+-\s+\d+$", nome_raw)
        return match.group(1) if match else None

    def _registrar_elemento(
        self, ptres: PtresReservaExtraidoDTO, indice: int, row: pd.Series
    ) -> ElementoExtraidoDTO:
        elemento = ElementoExtraidoDTO(
            codigo=CodigoNaturezaDespesa(row["elemento"]),
            valor=self._converter_valor(row[1]),
            indices=[indice],
        )
        ptres.elementos.append(elemento)

        return elemento

    def _registrar_item(
        self, elemento: ElementoExtraidoDTO, indice: int, row: pd.Series
    ) -> None:
        item = ItemExtraidoDTO(
            codigo=row[0],
            valor=self._converter_valor(row[1]),
            indices=[indice],
        )
        elemento.itens.append(item)

    @staticmethod
    def _converter_valor(valor: Decimal | str | int | float | None) -> Decimal:
        if valor is None or pd.isna(valor):
            return Decimal("0")
        return Decimal(valor)
