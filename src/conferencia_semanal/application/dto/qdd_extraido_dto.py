from dataclasses import dataclass, field
from decimal import Decimal

from conferencia_semanal.domain.value_objects.codigo_natureza_despesa import (
    CodigoNaturezaDespesa,
)


@dataclass
class ItemExtraidoDTO:
    codigo: str
    valor: Decimal
    indices: list[int]


@dataclass
class ElementoExtraidoDTO:
    codigo: CodigoNaturezaDespesa
    valor: Decimal
    indices: list[int]
    itens: list[ItemExtraidoDTO] = field(default_factory=list)


@dataclass
class PlanoInternoExtraidoDTO:
    codigo: str
    valor: Decimal
    indices: list[int]
    elementos: list[ElementoExtraidoDTO] = field(default_factory=list)


@dataclass
class PtresExtraidoDTO:
    codigo: str
    valor: Decimal
    indices: list[int]
    PIs: list[PlanoInternoExtraidoDTO] = field(default_factory=list)


@dataclass
class QDDExtraidoDTO:
    ptres: dict[str, PtresExtraidoDTO] = field(default_factory=dict)


@dataclass
class PtresReservaExtraidoDTO:
    codigo: str | None
    valor: Decimal
    indices: list[int]
    nome: str | None = None
    elementos: list[ElementoExtraidoDTO] = field(default_factory=list)


@dataclass
class QDDReservaExtraidoDTO:
    ptres: dict[str | None, PtresReservaExtraidoDTO] = field(default_factory=dict)


@dataclass
class PtresSeofReservaExtraidoDTO:
    nome: str | None
    valor: Decimal
    indices: list[int]
    elementos: list[ElementoExtraidoDTO] = field(default_factory=list)


@dataclass
class QDDSeofReservaExtraidoDTO:
    ptres: dict[str | None, PtresSeofReservaExtraidoDTO] = field(default_factory=dict)
