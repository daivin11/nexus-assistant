import pytest

from app.config import LocalConfig
from app.services.automation_engine import Automation
from app.services.commands import RuleInterpreter


@pytest.mark.parametrize(
    ("text", "command"),
    [
        ("Abra o YouTube.", "open_youtube"),
        ("Mostre os processos que mais usam memória.", "processes_memory"),
        ("Analise meu computador.", "diagnose"),
        ("Abra meu ambiente de desenvolvimento.", "development"),
    ],
)
def test_portuguese_intents(text, command):
    assert RuleInterpreter().interpret(text) == command


@pytest.mark.parametrize(
    "text",
    [
        "powershell Remove-Item C:",
        "Abra o YouTube e apague arquivos",
        "Não abra o YouTube",
        "python print(1)",
    ],
)
def test_unknown_or_compound_commands_rejected(text):
    assert RuleInterpreter().interpret(text) is None


def test_automation_validates_entire_routine_before_effects():
    called = []
    automation = Automation(LocalConfig(), opener=lambda kind, value: called.append((kind, value)))
    with pytest.raises(ValueError):
        automation.run("development")
    assert not called


def test_no_arbitrary_routine_or_unsafe_url():
    config = LocalConfig(websites={"bad": "file:///C:/secret"}, routines={"bad": ["site:bad"]})
    automation = Automation(config)
    with pytest.raises(ValueError):
        automation.run("bad")
    with pytest.raises(ValueError):
        automation.run("cmd.exe")
