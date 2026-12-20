from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.seof_reserva_classifier import (
    SeofReservaClassifier,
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

    qdd = SeofReservaClassifier(DiagnosticoClassifier(tmp_path)).executar(dados)

    assert set(qdd) == {
        "ATIVOS CIVIS DA UNIÃO",
        "PO 0001 - DEFESA DO INTERESSE PÚBLICO",
        "PO 0001- ASSISTÊNCIA PRÉ-ESCOLAR",
    }
    assert qdd["ATIVOS CIVIS DA UNIÃO"]["valor"] == Decimal("10.00")
    defesa = qdd["PO 0001 - DEFESA DO INTERESSE PÚBLICO"]
    assert defesa["valor"] == Decimal("25.00")
    assert defesa["elementos"] == [
        {
            "3.3.90.00.00": {
                "indices": [8],
                "valor": Decimal("25.00"),
                "itens": [
                    {"reserva técnica": {"indices": [8], "valor": Decimal("20.00")}},
                    {
                        "reserva técnica - fonte 3050": {
                            "indices": [12],
                            "valor": Decimal("5.00"),
                        }
                    },
                ],
            }
        },
        {
            "4.4.90.00.00": {
                "indices": [11],
                "valor": Decimal("0.00"),
                "itens": [
                    {"RESERVA TÉCNICA": {"indices": [11], "valor": Decimal("0.00")}}
                ],
            }
        },
    ]
    outro_bloco = qdd["PO 0001- ASSISTÊNCIA PRÉ-ESCOLAR"]
    assert outro_bloco["elementos"][0]["3.3.90.00.00"]["valor"] == Decimal("5.00")
