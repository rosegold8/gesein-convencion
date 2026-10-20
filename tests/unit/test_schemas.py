import pytest
from pydantic import ValidationError

from app.schemas import RegistrationIn, UnknownDepartmentError, check_department

pytestmark = pytest.mark.unit

DEPTS = ["tic", "redes", "otro"]


def test_valid_payload_normalizes(valid_payload):
    payload = dict(
        valid_payload,
        email="Ada@GESEIN.example",
        full_name="  Ada   Lovelace ",
        tshirt_size="xl",
        dietary="",
    )
    reg = RegistrationIn.model_validate(payload)
    assert reg.email == "ada@gesein.example"
    assert reg.full_name == "Ada Lovelace"
    assert reg.tshirt_size == "XL"
    assert reg.dietary is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("full_name", "A"),
        ("full_name", "x" * 81),
        ("email", "no-es-un-email"),
        ("tshirt_size", "XXXL"),
        ("dietary", "x" * 201),
        ("department", ""),
    ],
)
def test_invalid_fields(valid_payload, field, value):
    with pytest.raises(ValidationError):
        RegistrationIn.model_validate(dict(valid_payload, **{field: value}))


def test_missing_required(valid_payload):
    payload = dict(valid_payload)
    del payload["tshirt_size"]
    with pytest.raises(ValidationError):
        RegistrationIn.model_validate(payload)


def test_whitespace_only_name_rejected(valid_payload):
    with pytest.raises(ValidationError):
        RegistrationIn.model_validate(dict(valid_payload, full_name="   a   "))


def test_department_with_context(valid_payload):
    reg = RegistrationIn.model_validate(
        dict(valid_payload, department="REDES"), context={"departments": DEPTS}
    )
    assert reg.department == "redes"
    with pytest.raises(ValidationError):
        RegistrationIn.model_validate(
            dict(valid_payload, department="marketing"), context={"departments": DEPTS}
        )


def test_department_without_context_lowercases(valid_payload):
    reg = RegistrationIn.model_validate(dict(valid_payload, department="Sistemas"))
    assert reg.department == "sistemas"


def test_check_department():
    assert check_department(" TIC ", DEPTS) == "tic"
    with pytest.raises(UnknownDepartmentError):
        check_department("rrhh", DEPTS)


def test_booleans_default_false():
    reg = RegistrationIn.model_validate(
        {"full_name": "Bo", "email": "bo@gesein.example", "department": "tic", "tshirt_size": "L"}
    )
    assert reg.attends_bbq is False
    assert reg.attends_paintball is False
    assert reg.plus_one is False
    assert reg.brings_board_game is False
