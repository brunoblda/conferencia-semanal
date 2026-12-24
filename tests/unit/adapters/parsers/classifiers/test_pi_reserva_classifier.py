import json
from dataclasses import asdict
from decimal import Decimal

import pandas as pd
import pytest

from conferencia_semanal.adapters.parsers.classifiers.diagnostico_classifier import (
    DiagnosticoClassifier,
)
from conferencia_semanal.adapters.parsers.classifiers.pi_reserva_classifier import (
    PiReservaClassifier,
)
from conferencia_semanal.application.dto.qdd_extraido_dto import (
    ElementoExtraidoDTO,
    ItemExtraidoDTO,
    PtresReservaExtraidoDTO,
    QDDReservaExtraidoDTO,
)
from conferencia_semanal.domain.value_objects.codigo_natureza_despesa import (
    CodigoNaturezaDespesa,
)


def test_construcao_do_qdd_reserva_com_dtos_e_value_object(tmp_path):
    dados = pd.DataFrame(
        [
            ("PO 0001 - DEFESA - 172152", Decimal("10.50")),
            ("Aplicações diretas 3.3.90.00.00", Decimal("10.50")),
            ("reserva técnica", Decimal("5.25")),
            ("reserva técnica", Decimal("5.25")),
            (" ", Decimal("99.00")),
            ("Item sem valor", None),
            ("Aplicações diretas 3.3.90.00.00", None),
            ("reserva técnica", Decimal("0")),
            ("03.131.0031.2549.0053", None),
            ("Aplicações diretas 3.3.90.00.00", Decimal("99.00")),
            ("PO 0002 - CAPACITAÇÃO", Decimal("20.00")),
            ("DE RECURSOS - 172153", None),
            ("Aplicações diretas 4.4.90.00.00", Decimal("20.00")),
            ("reserva técnica", Decimal("20.00")),
            (None, None),
            ("03.122.0031.20TP.0053 - 172142", None),
            ("ATIVOS CIVIS", Decimal("40.00")),
            ("DA UNIÃO - NO DF", None),
            ("Aplicações diretas 3.1.90.00.00", Decimal("40.00")),
            ("reserva de pessoal", Decimal("40.00")),
        ]
    )
    dados_originais = dados.copy()
    classifier = PiReservaClassifier(DiagnosticoClassifier(tmp_path), diagnosticar=True)

    qdd = classifier.executar(dados)

    assert qdd == QDDReservaExtraidoDTO(
        ptres={
            "172152": PtresReservaExtraidoDTO(
                codigo="172152",
                valor=Decimal("10.50"),
                indices=[0],
                nome="PO 0001 - DEFESA",
                elementos=[
                    ElementoExtraidoDTO(
                        codigo=CodigoNaturezaDespesa("33900000"),
                        valor=Decimal("10.50"),
                        indices=[1],
                        itens=[
                            ItemExtraidoDTO("reserva técnica", Decimal("5.25"), [2]),
                            ItemExtraidoDTO("reserva técnica", Decimal("5.25"), [3]),
                        ],
                    ),
                    ElementoExtraidoDTO(
                        codigo=CodigoNaturezaDespesa("33900000"),
                        valor=Decimal("0"),
                        indices=[6],
                        itens=[ItemExtraidoDTO("reserva técnica", Decimal("0"), [7])],
                    ),
                ],
            ),
            "172153": PtresReservaExtraidoDTO(
                codigo="172153",
                valor=Decimal("20.00"),
                indices=[11],
                nome="PO 0002 - CAPACITAÇÃO DE RECURSOS",
                elementos=[
                    ElementoExtraidoDTO(
                        codigo=CodigoNaturezaDespesa("44900000"),
                        valor=Decimal("20.00"),
                        indices=[12],
                        itens=[
                            ItemExtraidoDTO("reserva técnica", Decimal("20.00"), [13])
                        ],
                    ),
                ],
            ),
            "172142": PtresReservaExtraidoDTO(
                codigo="172142",
                valor=Decimal("40.00"),
                indices=[15],
                nome="ATIVOS CIVIS DA UNIÃO - NO DF",
                elementos=[
                    ElementoExtraidoDTO(
                        codigo=CodigoNaturezaDespesa("31900000"),
                        valor=Decimal("40.00"),
                        indices=[18],
                        itens=[
                            ItemExtraidoDTO(
                                "reserva de pessoal", Decimal("40.00"), [19]
                            )
                        ],
                    ),
                ],
            ),
        }
    )
    pd.testing.assert_frame_equal(dados, dados_originais)
    assert (tmp_path / "dados-regex-PI_RESERVA.csv").is_file()
    dados_json = json.loads(
        (tmp_path / "dados-dict-PI_RESERVA.json").read_text(encoding="utf-8")
    )
    esperado = asdict(qdd)
    for ptres in esperado["ptres"].values():
        elementos = []
        for elemento in ptres["elementos"]:
            elemento["codigo"] = elemento["codigo"]["valor"]
            elementos.append({elemento["codigo"]: elemento})
        ptres["elementos"] = elementos
    assert dados_json == json.loads(json.dumps(esperado, default=str))


def test_acao_com_nome_em_uma_linha_e_valor_na_linha_seguinte(tmp_path):
    dados = pd.DataFrame(
        [
            ("03.131.0031.2549.0053 - 172151", None),
            ("COMUNICAÇÃO INSTITUCIONAL - NO DF", Decimal("30.00")),
        ]
    )
    qdd = PiReservaClassifier(DiagnosticoClassifier(tmp_path)).executar(dados)

    assert qdd.ptres["172151"] == PtresReservaExtraidoDTO(
        codigo="172151",
        valor=Decimal("30.00"),
        indices=[0],
        nome="COMUNICAÇÃO INSTITUCIONAL - NO DF",
    )


def test_ptres_sem_valor_na_linha_e_nas_vizinhas(tmp_path):
    dados = pd.DataFrame([("PO 0001 - DEFESA - 172152", None)])

    with pytest.raises(ValueError, match="PTRES 172152 sem valor"):
        PiReservaClassifier(DiagnosticoClassifier(tmp_path)).executar(dados)


def test_retorna_qdd_reserva_vazio_sem_gerar_diagnostico(tmp_path):
    classifier = PiReservaClassifier(DiagnosticoClassifier(tmp_path))

    assert classifier.executar(pd.DataFrame()) == QDDReservaExtraidoDTO()
    assert not list(tmp_path.iterdir())
