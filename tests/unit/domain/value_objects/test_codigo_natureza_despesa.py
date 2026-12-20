from dataclasses import FrozenInstanceError

import pytest

from conferencia_semanal.domain.value_objects.codigo_natureza_despesa import (
    CodigoNaturezaDespesa,
)


def test_normaliza_codigo_e_compara_por_valor():
    codigo = CodigoNaturezaDespesa("33903900")

    assert codigo.valor == "3.3.90.39.00"
    assert codigo == CodigoNaturezaDespesa(" 3.3.90.39.00 ")

    with pytest.raises(FrozenInstanceError):
        codigo.valor = "3.3.90.30.00"


@pytest.mark.parametrize("codigo", ["339039", "3..3.90.39.00", "3390390A"])
def test_rejeita_codigo_invalido(codigo):
    with pytest.raises(ValueError, match="inválido"):
        CodigoNaturezaDespesa(codigo)
