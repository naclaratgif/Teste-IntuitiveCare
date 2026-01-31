from src.process.validators import only_digits, valida_cnpj


def test_only_digits():
    assert only_digits("12.345.678/0001-95") == "12345678000195"


def test_valida_cnpj_ok():
    assert valida_cnpj("12.345.678/0001-95") is True


def test_valida_cnpj_fail():
    assert valida_cnpj("11.111.111/1111-11") is False
    assert valida_cnpj("123") is False
