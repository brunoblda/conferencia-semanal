import json
from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.seof_reserva_classifier import (
    SeofReservaClassifier,
)
from conferencia_semanal.application.dto.qdd_extraido_dto import (
    ElementoExtraidoDTO,
    ItemExtraidoDTO,
    PtresSeofReservaExtraidoDTO,
    QDDSeofReservaExtraidoDTO,
)
from conferencia_semanal.domain.value_objects.codigo_natureza_despesa import (
    CodigoNaturezaDespesa,
)


def test_agrupa_itens_pela_natureza_dentro_do_bloco(tmp_path):
    dados = pd.DataFrame(
        [
            ("RECURSOS DO ÓRGAO", Decimal("40.00")),
            ("ATIVOS CIVIS DA UNIÃO", Decimal("10.00")),
            (None, None),
            ("Despesas Correntes", Decimal("0.00")),
            ("reserva técnica 3.1.90.00.0", Decimal("10.00")),
            ("CABEÇALHO AUXILIAR", Decimal("25.00")),
            ("PO 0001 - DEFESA DO INTERESSE PÚBLICO", Decimal("25.00")),
            ("DESPESAS CORRENTES", Decimal("25.00")),
            ("reserva técnica 3.3.90.00.0", Decimal("20.00")),
            ("Identificador", "Plano Interno"),
            (None, None),
            ("RESERVA TÉCNICA 4.4.90.00.0", Decimal("0.00")),
            ("reserva técnica - fonte 3050 3.3.90.00.00", Decimal("5.00")),
            ("PO 0001- ASSISTÊNCIA PRÉ-ESCOLAR", Decimal("5.00")),
            (" DESPESAS CORRENTE ", Decimal("5.00")),
            ("reserva técnica 3.3.90.00.0", Decimal("5.00")),
            ("TÍTULO SEM SUBTOTAL", Decimal("10.00")),
        ]
    )

    classifier = SeofReservaClassifier(
        DiagnosticoClassifier(tmp_path), diagnosticar=True
    )
    qdd = classifier.executar(dados)

    assert isinstance(qdd, QDDSeofReservaExtraidoDTO)
    assert set(qdd.ptres) == {
        "ATIVOS CIVIS DA UNIÃO",
        "PO 0001 - DEFESA DO INTERESSE PÚBLICO",
        "PO 0001- ASSISTÊNCIA PRÉ-ESCOLAR",
    }
    ativos = qdd.ptres["ATIVOS CIVIS DA UNIÃO"]
    assert ativos.nome == "ATIVOS CIVIS DA UNIÃO"
    assert ativos.valor == Decimal("10.00")
    titulo_defesa = "PO 0001 - DEFESA DO INTERESSE PÚBLICO"
    assert qdd.ptres[titulo_defesa] == PtresSeofReservaExtraidoDTO(
        nome=titulo_defesa,
        valor=Decimal("25.00"),
        indices=[7],
        elementos=[
            ElementoExtraidoDTO(
                codigo=CodigoNaturezaDespesa("33900000"),
                valor=Decimal("25.00"),
                indices=[8],
                itens=[
                    ItemExtraidoDTO("reserva técnica", Decimal("20.00"), [8]),
                    ItemExtraidoDTO(
                        "reserva técnica - fonte 3050", Decimal("5.00"), [12]
                    ),
                ],
            ),
            ElementoExtraidoDTO(
                codigo=CodigoNaturezaDespesa("44900000"),
                valor=Decimal("0.00"),
                indices=[11],
                itens=[ItemExtraidoDTO("RESERVA TÉCNICA", Decimal("0.00"), [11])],
            ),
        ],
    )
    outro_bloco = qdd.ptres["PO 0001- ASSISTÊNCIA PRÉ-ESCOLAR"]
    assert outro_bloco.elementos[0].valor == Decimal("5.00")

    assert (tmp_path / "dados-regex-SEOF_RESERVA.csv").is_file()
    dados_json = json.loads(
        (tmp_path / "dados-dict-SEOF_RESERVA.json").read_text(encoding="utf-8")
    )
    defesa_json = dados_json["ptres"][titulo_defesa]
    assert "codigo" not in defesa_json
    assert defesa_json["nome"] == titulo_defesa
    assert defesa_json["elementos"][0] == {
        "3.3.90.00.00": {
            "codigo": "3.3.90.00.00",
            "indices": [8],
            "valor": "25.00",
            "itens": [
                {"codigo": "reserva técnica", "valor": "20.00", "indices": [8]},
                {
                    "codigo": "reserva técnica - fonte 3050",
                    "valor": "5.00",
                    "indices": [12],
                },
            ],
        },
    }


def test_preserva_bloco_sem_titulo_e_itens_de_mesma_descricao(tmp_path):
    dados = pd.DataFrame(
        [
            ("Despesas Correntes", Decimal("15.00")),
            ("reserva técnica 3.3.90.00.0", None),
            ("reserva técnica 3.3.90.00.00", Decimal("15.00")),
        ]
    )

    qdd = SeofReservaClassifier(DiagnosticoClassifier(tmp_path)).executar(dados)

    assert qdd.ptres == {
        None: PtresSeofReservaExtraidoDTO(
            nome=None,
            valor=Decimal("0"),
            indices=[0],
            elementos=[
                ElementoExtraidoDTO(
                    codigo=CodigoNaturezaDespesa("33900000"),
                    valor=Decimal("15.00"),
                    indices=[1],
                    itens=[
                        ItemExtraidoDTO("reserva técnica", Decimal("0"), [1]),
                        ItemExtraidoDTO("reserva técnica", Decimal("15.00"), [2]),
                    ],
                ),
            ],
        )
    }
