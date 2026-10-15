import pytest

from app.assistant import (
    DEPARTMENT_LINES,
    TemplateWelcomeGenerator,
    WelcomeGenerator,
    get_default_generator,
)
from app.config import department_ids
from app.schemas import RegistrationIn

pytestmark = pytest.mark.unit


def make_reg(**overrides) -> RegistrationIn:
    data = {
        "full_name": "Grace Hopper",
        "email": "grace@gesein.example",
        "department": "sistemas",
        "attends_bbq": True,
        "attends_paintball": False,
        "tshirt_size": "S",
        "plus_one": False,
    }
    data.update(overrides)
    return RegistrationIn.model_validate(data)


def test_default_generator_implements_interface():
    gen = get_default_generator()
    assert isinstance(gen, WelcomeGenerator)
    assert isinstance(gen, TemplateWelcomeGenerator)


def test_deterministic_for_same_email():
    gen = TemplateWelcomeGenerator()
    reg = make_reg()
    assert gen.generate(reg) == gen.generate(reg)
    # el email se normaliza: misma semilla con mayúsculas
    assert gen.generate(make_reg(email="GRACE@gesein.example")) == gen.generate(reg)


def test_mentions_first_name():
    msg = TemplateWelcomeGenerator().generate(make_reg(full_name="  Grace   Brewster Hopper "))
    assert "Grace" in msg


def test_different_emails_can_produce_different_messages():
    gen = TemplateWelcomeGenerator()
    messages = {gen.generate(make_reg(email=f"user{i}@gesein.example")) for i in range(20)}
    assert len(messages) > 1


def test_department_line_is_used():
    gen = TemplateWelcomeGenerator()
    for dept, lines in DEPARTMENT_LINES.items():
        msg = gen.generate(make_reg(department=dept))
        assert any(line in msg for line in lines), dept


def test_unknown_department_falls_back_to_otro():
    msg = TemplateWelcomeGenerator().generate(make_reg(department="marketing"))
    assert any(line in msg for line in DEPARTMENT_LINES["otro"])


def test_all_event_departments_have_templates(event_config):
    for dept in department_ids(event_config):
        assert dept in DEPARTMENT_LINES
        assert len(DEPARTMENT_LINES[dept]) >= 3


def test_activities_change_message():
    gen = TemplateWelcomeGenerator()
    with_pb = gen.generate(make_reg(attends_paintball=True, attends_bbq=True, plus_one=True))
    no_pb = gen.generate(make_reg(attends_paintball=False, attends_bbq=False))
    assert "paintball" in with_pb.lower()
    assert with_pb != no_pb
    assert "acompañante" in with_pb
