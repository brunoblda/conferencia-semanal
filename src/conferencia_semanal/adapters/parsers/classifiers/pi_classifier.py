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
    PlanoInternoExtraidoDTO,
    PtresExtraidoDTO,
    QDDExtraidoDTO,
)
from conferencia_semanal.application.dto.tipo_tabela import TipoTabela
from conferencia_semanal.domain.value_objects.codigo_natureza_despesa import (
    CodigoNaturezaDespesa,
)


class PiClassifier:
    def __init__(self, diagnostico: DiagnosticoClassifier, diagnosticar: bool = False):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.PLANO_INTERNO

    def executar(self, data: pd.DataFrame) -> QDDExtraidoDTO:
        PTRES_pattern = r"([0-9]{6})"
        pi_pattern = r"^(?!PO)(?=.{1,11} - )([A-Z0-9]+(?:[- ][A-Z0-9]+)*) - "
        elemento_pattern = r"([0-9]\.[0-9]\.[0-9]{2}\.[0-9]{2}\.00)"
        item_pattern = r"(^[0-9]{2}\.[0-9]{2}\.[0-9]{2})"
        patterns = {
            "PTRES": PTRES_pattern,
            "pi": pi_pattern,
            "elemento": elemento_pattern,
            "item": item_pattern,
        }

        data_regex_applied = data_regex_application(data, patterns)

        qdd = self._montar_qdd(data_regex_applied)

        if self.diagnosticar:
            self.diagnostico.executar_regex(data_regex_applied, self.tipo)
            self.diagnostico.executar_dict(qdd, self.tipo)

        return qdd

    def _montar_qdd(self, data: pd.DataFrame) -> QDDExtraidoDTO:

        qdd = QDDExtraidoDTO()
        current_ptres: PtresExtraidoDTO | None = None
        current_pi: PlanoInternoExtraidoDTO | None = None
        current_elemento: ElementoExtraidoDTO | None = None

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

    def _registrar_ptres(
        self, qdd: QDDExtraidoDTO, data: pd.DataFrame, indice: int, row: pd.Series
    ) -> PtresExtraidoDTO:
        valor = row[1]
        proximo_indice = indice + 1
        indice_anterior = indice - 1

        for indice_vizinho in (proximo_indice, indice_anterior):
            if pd.notna(valor):
                break
            if indice_vizinho in data.index:
                valor = data.at[indice_vizinho, 1]

        ptres = PtresExtraidoDTO(
            codigo=row["PTRES"],
            valor=self._converter_valor(valor),
            indices=[indice],
        )
        qdd.ptres[ptres.codigo] = ptres

        return ptres

    def _registrar_pi(
        self, ptres: PtresExtraidoDTO, indice: int, row: pd.Series
    ) -> PlanoInternoExtraidoDTO:
        pi = PlanoInternoExtraidoDTO(
            codigo=row["pi"],
            valor=self._converter_valor(row[1]),
            indices=[indice],
        )
        ptres.PIs.append(pi)

        return pi

    def _registrar_elemento(
        self, pi: PlanoInternoExtraidoDTO, indice: int, row: pd.Series
    ) -> ElementoExtraidoDTO:
        elemento = ElementoExtraidoDTO(
            codigo=CodigoNaturezaDespesa(row["elemento"]),
            valor=self._converter_valor(row[1]),
            indices=[indice],
        )
        pi.elementos.append(elemento)

        return elemento

    def _registrar_item(
        self, elemento: ElementoExtraidoDTO, indice: int, row: pd.Series
    ) -> None:
        item = ItemExtraidoDTO(
            codigo=row["item"],
            valor=self._converter_valor(row[1]),
            indices=[indice],
        )
        elemento.itens.append(item)

    @staticmethod
    def _converter_valor(valor: Decimal | str | int | float | None) -> Decimal:
        if valor is None or pd.isna(valor):
            return Decimal("0")
        return Decimal(valor)
