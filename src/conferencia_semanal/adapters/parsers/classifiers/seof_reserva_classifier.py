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
    PtresSeofReservaExtraidoDTO,
    QDDSeofReservaExtraidoDTO,
)
from conferencia_semanal.application.dto.tipo_tabela import TipoTabela
from conferencia_semanal.domain.value_objects.codigo_natureza_despesa import (
    CodigoNaturezaDespesa,
)


class SeofReservaClassifier:
    def __init__(self, diagnostico: DiagnosticoClassifier, diagnosticar: bool = False):
        self.diagnostico = diagnostico
        self.diagnosticar = diagnosticar
        self.tipo = TipoTabela.SEOF_RESERVA

    def executar(self, data: pd.DataFrame) -> QDDSeofReservaExtraidoDTO:
        # A natureza da despesa aparece no fim da descrição de cada item.
        natureza = r"[0-9]\.[0-9]\.[0-9]{2}\.[0-9]{2}\.0{1,2}"
        patterns = {
            "despesas_correntes": r"(?i)^\s*(Despesas?\s+Correntes?)\s*$",
            "elemento": rf"(?<=\s)({natureza})\s*$",
            "item": rf"^\s*(\S.*?)\s+{natureza}\s*$",
        }

        data_regex_applied = data_regex_application(data, patterns)
        qdd = self._montar_qdd(data_regex_applied)

        if self.diagnosticar:
            self.diagnostico.executar_regex(data_regex_applied, self.tipo)
            self.diagnostico.executar_dict(qdd, self.tipo)

        return qdd

    def _montar_qdd(self, data: pd.DataFrame) -> QDDSeofReservaExtraidoDTO:
        qdd = QDDSeofReservaExtraidoDTO()
        current_ptres: PtresSeofReservaExtraidoDTO | None = None
        current_elemento: ElementoExtraidoDTO | None = None

        for indice, row in data.iterrows():
            if pd.notna(row["despesas_correntes"]):
                current_ptres = self._registrar_ptres(qdd, data, indice)
                current_elemento = None

            if pd.notna(row["elemento"]) and current_ptres is not None:
                current_elemento = self._registrar_elemento(current_ptres, indice, row)

            if pd.notna(row["item"]) and current_elemento is not None:
                self._registrar_item(current_elemento, indice, row)

        return qdd

    def _registrar_ptres(
        self, qdd: QDDSeofReservaExtraidoDTO, data: pd.DataFrame, indice: int
    ) -> PtresSeofReservaExtraidoDTO:
        valor = Decimal("0")
        nome = None
        upper_pattern = r"^[A-ZÀ-ÖØ-Þ0-9\s._-]+$"

        for indice_anterior in (indice - 1, indice - 2):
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
                nome = texto_anterior
                valor = valor_anterior
                break

        ptres = PtresSeofReservaExtraidoDTO(
            nome=nome,
            valor=valor,
            indices=[indice],
        )
        qdd.ptres[nome] = ptres
        return ptres

    def _registrar_elemento(
        self, ptres: PtresSeofReservaExtraidoDTO, indice: int, row: pd.Series
    ) -> ElementoExtraidoDTO:
        codigo = row["elemento"]
        if codigo.endswith(".0"):
            codigo += "0"

        natureza = CodigoNaturezaDespesa(codigo)
        valor = self._converter_valor(row[1])
        for elemento in ptres.elementos:
            if elemento.codigo == natureza:
                elemento.valor += valor
                return elemento

        elemento = ElementoExtraidoDTO(codigo=natureza, valor=valor, indices=[indice])
        ptres.elementos.append(elemento)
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
