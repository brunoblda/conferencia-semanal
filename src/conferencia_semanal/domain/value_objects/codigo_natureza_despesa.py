import re
from dataclasses import dataclass


@dataclass(frozen=True)
class CodigoNaturezaDespesa:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str):
            raise TypeError("O código de natureza da despesa deve ser uma string.")

        codigo = self.valor.strip()
        if not re.fullmatch(
            r"[0-9]{8}|[0-9]\.[0-9]\.[0-9]{2}\.[0-9]{2}\.[0-9]{2}", codigo
        ):
            raise ValueError(f"Código de natureza da despesa inválido: {self.valor}")

        digitos = codigo.replace(".", "")
        codigo_formatado = (
            f"{digitos[0]}.{digitos[1]}.{digitos[2:4]}.{digitos[4:6]}.{digitos[6:8]}"
        )
        object.__setattr__(self, "valor", codigo_formatado)
