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


class SeofClassifier:
    def __init__(self, diagnostico: DiagnosticoClassifier, diagnosticar: bool = False):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.SEOF

    def executar(self, data: pd.DataFrame) -> QDDExtraidoDTO:
        # No SEOF, PTRES e elementos têm seis dígitos. Elementos começam por 3 ou 4.
        patterns = {
            "ptres": r"^(?![34])([0-9]{6}) - ",
            "pi": r"^(?![0-9]{6} - )(?=.{1,11} - )([A-Z0-9]+(?:[- ][A-Z0-9]+)*) - ",
            "elemento": r"^([34][0-9]{5}) - ",
            "item": r"^([0-9]{2}\.[0-9]{2}\.[0-9]{2})(?![0-9.])",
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

    def _registrar_ptres(
        self, qdd: QDDExtraidoDTO, indice: int, row: pd.Series
    ) -> PtresExtraidoDTO:
        ptres = PtresExtraidoDTO(
            codigo=row["ptres"],
            valor=self._converter_valor(row[1]),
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
        codigo = row["elemento"]
        # O SEOF omite os dois dígitos de desdobramento do elemento.
        elemento = ElementoExtraidoDTO(
            codigo=CodigoNaturezaDespesa(f"{codigo}00"),
            valor=self._converter_valor(row[1]),
            indices=[indice],
        )
        pi.elementos.append(elemento)
        return elemento

    def _registrar_item(
        self, elemento: ElementoExtraidoDTO, indice: int, row: pd.Series
    ) -> None:
        codigo = row["item"]
        valor = self._converter_valor(row[1])

        for item in elemento.itens:
            if item.codigo == codigo:
                item.indices.append(indice)
                item.valor += valor
                return

        elemento.itens.append(
            ItemExtraidoDTO(codigo=codigo, valor=valor, indices=[indice])
        )

    @staticmethod
    def _converter_valor(valor: Decimal | str | int | float | None) -> Decimal:
        if valor is None or pd.isna(valor):
            return Decimal("0")
        return Decimal(valor)
