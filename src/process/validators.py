import re
from typing import Iterable


def only_digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def valida_cnpj(cnpj: str) -> bool:
    cnpj = only_digits(cnpj)
    if len(cnpj) != 14:
        return False
    if cnpj == cnpj[0] * 14:
        return False

    def calc_digit(base: str, factors: Iterable[int]) -> str:
        total = sum(int(n) * f for n, f in zip(base, factors))
        mod = total % 11
        return "0" if mod < 2 else str(11 - mod)

    base = cnpj[:12]
    d1 = calc_digit(base, [5,4,3,2,9,8,7,6,5,4,3,2])
    d2 = calc_digit(base + d1, [6,5,4,3,2,9,8,7,6,5,4,3,2])
    return cnpj[-2:] == d1 + d2
