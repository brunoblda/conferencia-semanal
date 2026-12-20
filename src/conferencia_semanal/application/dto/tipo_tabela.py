from enum import StrEnum


class TipoTabela(StrEnum):
    PLANO_INTERNO = "PI"
    SEOF = "SEOF"
    SIAFI = "SIAFI"
    PLANO_INTERNO_RESERVA = "PI_RESERVA"
    SEOF_RESERVA = "SEOF_RESERVA"
    SIAFI_RESERVA = "SIAFI_RESERVA"
