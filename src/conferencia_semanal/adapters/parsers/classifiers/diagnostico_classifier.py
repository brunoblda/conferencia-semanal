import json
from dataclasses import fields, is_dataclass
from decimal import Decimal
from pathlib import Path

import pandas as pd

from conferencia_semanal.application.dto.qdd_extraido_dto import (
    PlanoInternoExtraidoDTO,
    PtresExtraidoDTO,
    PtresReservaExtraidoDTO,
    PtresSeofReservaExtraidoDTO,
    QDDExtraidoDTO,
    QDDReservaExtraidoDTO,
    QDDSeofReservaExtraidoDTO,
)
from conferencia_semanal.application.dto.tipo_tabela import TipoTabela
from conferencia_semanal.domain.value_objects.codigo_natureza_despesa import (
    CodigoNaturezaDespesa,
)


class DiagnosticoClassifier:
    def __init__(self, path_diagnostico: Path) -> None:
        self.path_diagnostico = path_diagnostico

    def executar_regex(self, dados: pd.DataFrame, tipo_tabela: TipoTabela) -> None:
        path_arquivo = self.path_diagnostico / f"dados-regex-{tipo_tabela}.csv"
        path_arquivo.parent.mkdir(parents=True, exist_ok=True)
        dados.to_csv(path_arquivo, index=False)

    def executar_dict(
        self,
        qdd: dict | QDDExtraidoDTO | QDDReservaExtraidoDTO | QDDSeofReservaExtraidoDTO,
        tipo_tabela: TipoTabela,
    ) -> None:
        with open(
            self.path_diagnostico / f"dados-dict-{tipo_tabela}.json",
            "w",
            encoding="utf-8",
        ) as arquivo:
            json.dump(
                qdd,
                arquivo,
                ensure_ascii=False,
                indent=2,
                default=self._serializar_valor,
            )

    def _serializar_valor(self, valor: object) -> str | dict:
        if isinstance(valor, CodigoNaturezaDespesa):
            return valor.valor
        if is_dataclass(valor) and not isinstance(valor, type):
            dados = {campo.name: getattr(valor, campo.name) for campo in fields(valor)}
            if isinstance(valor, PtresExtraidoDTO):
                dados["PIs"] = [{pi.codigo: pi} for pi in valor.PIs]
            elif isinstance(
                valor,
                (
                    PlanoInternoExtraidoDTO,
                    PtresReservaExtraidoDTO,
                    PtresSeofReservaExtraidoDTO,
                ),
            ):
                dados["elementos"] = [
                    {elemento.codigo.valor: elemento} for elemento in valor.elementos
                ]
            return dados
        if isinstance(valor, Decimal):
            return str(valor)
        return str(valor) if valor is not None else ""
