from datetime import date
from decimal import Decimal
from typing import Any

from bank_ledger.classifier import SUSPENSE, classify_all, classify_with_llm
from bank_ledger.fake_llm import FakeLLM
from bank_ledger.gemini_client import LLMError
from bank_ledger.rules import Rule
from bank_ledger.statement import Transaction

ACCOUNTS = ["Service Revenue", "Office Supplies", "Advertising & Marketing", "Owner's Drawings"]


def txn(row: int, desc: str, debit: str = "0", credit: str = "0") -> Transaction:
    return Transaction(row, date(2026, 10, 1), desc, Decimal(debit), Decimal(credit), Decimal("0"))


class StubLLM:
    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.response, self.error = response, error

    def generate_json(self, prompt: str, schema: dict[str, Any] | None = None) -> Any:
        if self.error:
            raise self.error
        return self.response


def test_rules_win_before_ai() -> None:
    rules = [Rule("Service Revenue", ("IBFT IN",), "in")]
    llm = FakeLLM()
    result = classify_all([txn(1, "IBFT IN FROM CLIENT", credit="100")], rules, ACCOUNTS, llm, 0.75)
    assert result[1].source == "rule" and result[1].account == "Service Revenue"
    assert llm.calls == 0


def test_rule_direction_is_respected() -> None:
    rules = [Rule("Service Revenue", ("IBFT",), "in")]
    result = classify_all([txn(1, "IBFT OUT TO VENDOR ADS", debit="50")], rules, ACCOUNTS, FakeLLM(), 0.75)
    assert result[1].source == "ai"
    assert result[1].account == "Advertising & Marketing"


def test_low_confidence_goes_to_suspense_with_suggestion() -> None:
    result = classify_with_llm([txn(8, "ATM CASH WDL", debit="25000")], ACCOUNTS, FakeLLM(), 0.75)
    assert result[8].account == SUSPENSE
    assert result[8].suggested == "Owner's Drawings"


def test_unknown_account_from_ai_goes_to_suspense() -> None:
    llm = StubLLM({"classifications": [{"id": 1, "account": "Crypto Gains", "confidence": 0.99, "reason": "x"}]})
    result = classify_with_llm([txn(1, "MYSTERY", debit="10")], ACCOUNTS, llm, 0.75)
    assert result[1].account == SUSPENSE
    assert "unknown account" in result[1].reason


def test_missing_ai_answer_and_api_failure_go_to_suspense() -> None:
    missing = classify_with_llm([txn(1, "A", debit="1")], ACCOUNTS, StubLLM({"classifications": []}), 0.75)
    failed = classify_with_llm([txn(1, "A", debit="1")], ACCOUNTS, StubLLM(error=LLMError("quota")), 0.75)
    assert missing[1].account == failed[1].account == SUSPENSE
    assert "quota" in failed[1].reason


def test_bare_list_response_is_accepted() -> None:
    llm = StubLLM([{"id": 1, "account": "Office Supplies", "confidence": 0.9, "reason": "paper"}])
    result = classify_with_llm([txn(1, "PAPER", debit="10")], ACCOUNTS, llm, 0.75)
    assert result[1].account == "Office Supplies" and result[1].source == "ai"
