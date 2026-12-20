from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.seof_classifier import (
    SeofClassifier,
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

    qdd = SeofClassifier(DiagnosticoClassifier(tmp_path)).executar(dados)

    assert set(qdd) == {"172140", "192345"}
    ptres = qdd["172140"]
    assert ptres["valor"] == Decimal("25.00")
    pi = ptres["PIs"][0]["50-PREVID"]
    assert pi["valor"] == Decimal("0")
    assert pi["elementos"] == [
        {
            "319086": {
                "indices": [2],
                "valor": Decimal("0.00"),
                "itens": [{"86.04.01": {"indices": [5], "valor": Decimal("0.00")}}],
            }
        }
    ]
    assert qdd["192345"] == {"indices": [6], "valor": Decimal("0"), "PIs": []}
