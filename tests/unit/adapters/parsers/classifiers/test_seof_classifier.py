import json
from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.seof_classifier import (
    SeofClassifier,
)
from conferencia_semanal.application.dto.qdd_extraido_dto import (
    ElementoExtraidoDTO,
    ItemExtraidoDTO,
    PlanoInternoExtraidoDTO,
    PtresExtraidoDTO,
    QDDExtraidoDTO,
)
from conferencia_semanal.domain.value_objects.codigo_natureza_despesa import (
    CodigoNaturezaDespesa,
)


def test_classifica_elemento_e_item_no_ptres_correto(tmp_path):
    dados = pd.DataFrame(
        [
            ("172140 - PTRES", Decimal("25.00")),
            ("50-PREVID - PLANO INTERNO", None),
            ("319086 - ELEMENTO", Decimal("0.00")),
            ("Identificador", "Plano Interno"),
            (None, None),
            ("86.04.01 Item", Decimal("0.00")),
            ("192345 - OUTRO PTRES", None),
            ("86.04.02 Item sem elemento", Decimal("99.00")),
        ]
    )

    classifier = SeofClassifier(DiagnosticoClassifier(tmp_path), diagnosticar=True)
    qdd = classifier.executar(dados)

    assert qdd == QDDExtraidoDTO(
        ptres={
            "172140": PtresExtraidoDTO(
                codigo="172140",
                valor=Decimal("25.00"),
                indices=[0],
                PIs=[
                    PlanoInternoExtraidoDTO(
                        codigo="50-PREVID",
                        valor=Decimal("0"),
                        indices=[1],
                        elementos=[
                            ElementoExtraidoDTO(
                                codigo=CodigoNaturezaDespesa("3.1.90.86.00"),
                                valor=Decimal("0.00"),
                                indices=[2],
                                itens=[
                                    ItemExtraidoDTO("86.04.01", Decimal("0.00"), [5])
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            "192345": PtresExtraidoDTO(
                codigo="192345", valor=Decimal("0"), indices=[6]
            ),
        }
    )
    assert (tmp_path / "dados-regex-SEOF.csv").is_file()
    dados_json = json.loads(
        (tmp_path / "dados-dict-SEOF.json").read_text(encoding="utf-8")
    )
    pi = dados_json["ptres"]["172140"]["PIs"][0]["50-PREVID"]
    assert pi["elementos"] == [
        {
            "3.1.90.86.00": {
                "codigo": "3.1.90.86.00",
                "valor": "0.00",
                "indices": [2],
                "itens": [{"codigo": "86.04.01", "valor": "0.00", "indices": [5]}],
            },
        },
    ]


def test_soma_itens_repetidos_dentro_do_mesmo_elemento(tmp_path):
    dados = pd.DataFrame(
        [
            ("172140 - PTRES", Decimal("25.00")),
            ("50-PREVID - PLANO INTERNO", Decimal("25.00")),
            ("319086 - ELEMENTO", Decimal("5.00")),
            ("86.04.01 Item", Decimal("2.20")),
            ("86.04.02 Outro item", Decimal("0.50")),
            ("86.04.01 Item repetido", Decimal("2.30")),
            ("86.04.01 Item sem valor", None),
            ("319086 - ELEMENTO EM OUTRO BLOCO", Decimal("20.00")),
            ("86.04.01 Item de outro bloco", Decimal("20.00")),
        ]
    )

    qdd = SeofClassifier(DiagnosticoClassifier(tmp_path)).executar(dados)

    primeiro, segundo = qdd.ptres["172140"].PIs[0].elementos
    assert primeiro.codigo == segundo.codigo == CodigoNaturezaDespesa("31908600")
    assert primeiro.itens == [
        ItemExtraidoDTO("86.04.01", Decimal("4.50"), [3, 5, 6]),
        ItemExtraidoDTO("86.04.02", Decimal("0.50"), [4]),
    ]
    assert segundo.itens == [ItemExtraidoDTO("86.04.01", Decimal("20.00"), [8])]
