import json
from dataclasses import asdict
from decimal import Decimal

import pandas as pd

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.pi_classifier import PiClassifier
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


def test_construcao_do_qdd_extraido_com_dtos_e_value_object(tmp_path):
    dados = pd.DataFrame(
        [
            ("PTRES 172140", None),
            ("DESCRIÇÃO DO PTRES", Decimal("125.25")),
            ("50-PREVID - PLANO INTERNO", Decimal("125.25")),
            ("3.3.90.39.00 - ELEMENTO", Decimal("100.25")),
            ("39.01.01 Item", Decimal("100.25")),
            ("3.3.90.30.00 - ELEMENTO", Decimal("25.00")),
            ("30.01.01 Item", Decimal("25.00")),
            ("OUTRO - PLANO INTERNO", None),
            ("39.01.02 Item sem elemento", Decimal("99.00")),
            ("PTRES 192345", Decimal("0")),
            ("3.3.90.39.00 - Elemento sem PI", Decimal("99.00")),
        ]
    )
    dados_originais = dados.copy()
    classifier = PiClassifier(DiagnosticoClassifier(tmp_path), diagnosticar=True)

    qdd = classifier.executar(dados)

    assert qdd == QDDExtraidoDTO(
        ptres={
            "172140": PtresExtraidoDTO(
                codigo="172140",
                valor=Decimal("125.25"),
                indices=[0],
                PIs=[
                    PlanoInternoExtraidoDTO(
                        codigo="50-PREVID",
                        valor=Decimal("125.25"),
                        indices=[2],
                        elementos=[
                            ElementoExtraidoDTO(
                                codigo=CodigoNaturezaDespesa("33903900"),
                                valor=Decimal("100.25"),
                                indices=[3],
                                itens=[
                                    ItemExtraidoDTO(
                                        codigo="39.01.01",
                                        valor=Decimal("100.25"),
                                        indices=[4],
                                    )
                                ],
                            ),
                            ElementoExtraidoDTO(
                                codigo=CodigoNaturezaDespesa("33903000"),
                                valor=Decimal("25.00"),
                                indices=[5],
                                itens=[
                                    ItemExtraidoDTO(
                                        codigo="30.01.01",
                                        valor=Decimal("25.00"),
                                        indices=[6],
                                    )
                                ],
                            ),
                        ],
                    ),
                    PlanoInternoExtraidoDTO(
                        codigo="OUTRO", valor=Decimal("0"), indices=[7]
                    ),
                ],
            ),
            "192345": PtresExtraidoDTO(
                codigo="192345", valor=Decimal("0"), indices=[9]
            ),
        }
    )
    pd.testing.assert_frame_equal(dados, dados_originais)
    assert (tmp_path / "dados-regex-PI.csv").is_file()
    dados_json = json.loads(
        (tmp_path / "dados-dict-PI.json").read_text(encoding="utf-8")
    )
    esperado = asdict(qdd)
    planos_esperados = esperado["ptres"]["172140"]["PIs"]
    elementos_esperados = planos_esperados[0]["elementos"]
    elementos_esperados[0]["codigo"] = "3.3.90.39.00"
    elementos_esperados[1]["codigo"] = "3.3.90.30.00"
    planos_esperados[0]["elementos"] = [
        {"3.3.90.39.00": elementos_esperados[0]},
        {"3.3.90.30.00": elementos_esperados[1]},
    ]
    esperado["ptres"]["172140"]["PIs"] = [
        {"50-PREVID": planos_esperados[0]},
        {"OUTRO": planos_esperados[1]},
    ]
    assert dados_json == json.loads(json.dumps(esperado, default=str))


def test_diagnostico_preserva_codigos_repetidos_nas_listas(tmp_path):
    dados = pd.DataFrame(
        [
            ("PTRES 172140", Decimal("50.00")),
            ("50-PREVID - PLANO INTERNO", Decimal("30.00")),
            ("3.3.90.39.00 - ELEMENTO", Decimal("10.00")),
            ("3.3.90.39.00 - ELEMENTO", Decimal("20.00")),
            ("50-PREVID - PLANO INTERNO", Decimal("20.00")),
            ("3.3.90.39.00 - ELEMENTO", Decimal("20.00")),
        ]
    )
    classifier = PiClassifier(DiagnosticoClassifier(tmp_path), diagnosticar=True)

    classifier.executar(dados)

    dados_json = json.loads(
        (tmp_path / "dados-dict-PI.json").read_text(encoding="utf-8")
    )
    planos = dados_json["ptres"]["172140"]["PIs"]
    assert [pi["50-PREVID"]["valor"] for pi in planos] == ["30.00", "20.00"]
    elementos = planos[0]["50-PREVID"]["elementos"]
    assert [elemento["3.3.90.39.00"]["valor"] for elemento in elementos] == [
        "10.00",
        "20.00",
    ]


def test_retorna_qdd_vazio_sem_gerar_diagnostico(tmp_path):
    classifier = PiClassifier(DiagnosticoClassifier(tmp_path))

    assert classifier.executar(pd.DataFrame()) == QDDExtraidoDTO()
    assert not list(tmp_path.iterdir())
