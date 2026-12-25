import json
from pathlib import Path

import pytest

from contractiq import baseline, pipeline
from contractiq.pdf_text import Document, UnreadablePDF, read_pdf
from contractiq.schema import Extraction, FieldResult
from contractiq.verify import find_page
from evaluate import is_correct

SAMPLES = Path(__file__).parent.parent / "data" / "samples"


def test_real_quote_is_found_with_its_page_even_across_a_line_break():
    document = Document(["The rent is\nPKR 45,000.", "The deposit is PKR 90,000."])
    assert find_page("the rent is PKR 45,000", document) == 1
    assert find_page("deposit is PKR 90,000", document) == 2
    assert find_page("PKR 45,000. The deposit", document) == 1  # runs over the page break


def test_invented_or_altered_quote_is_rejected():
    document = Document(["The rent is PKR 45,000."])
    assert find_page("The rent is PKR 54,000.", document) is None
    assert find_page("", document) is None
    assert find_page(None, document) is None


def test_invented_quote_is_shown_as_unverified():
    document = read_pdf(SAMPLES / "01_house_hayatabad.pdf")
    result = baseline.extract(document.text)
    result.renewal_terms = FieldResult(value="automatic", quote="This lease renews forever.")
    fields = pipeline.check_fields(result, document)
    assert fields["renewal_terms"].status == "Unverified"
    assert fields["monthly_rent"].status == "Verified"


def test_missing_terms_are_not_found():
    document = read_pdf(SAMPLES / "05_house_missing_terms.pdf")
    fields = pipeline.check_fields(baseline.extract(document.text), document)
    assert fields["notice_period"].status == "Not found"
    assert fields["renewal_terms"].status == "Not found"


def test_file_that_is_not_a_pdf_gives_a_clear_error(tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_text("hello")
    with pytest.raises(UnreadablePDF):
        read_pdf(bad)


def test_short_forms_do_not_end_a_sentence():
    assert len(baseline.sentences("1. Mr. Ali Khan lives at Gulbahar No. 2, Peshawar and pays PKR 45000. He pays monthly.")) == 2


def test_notice_deadline():
    assert baseline.notice_deadline("2026-12-31", "2 months") == "2026-10-31"
    assert baseline.notice_deadline("2027-03-31", "1 months") == "2027-02-28"
    assert baseline.notice_deadline("2026-12-31", "30 days") == "2026-12-01"


def test_scoring():
    assert is_correct("monthly_rent", "PKR 45,000", "45000")
    assert not is_correct("monthly_rent", "4500", "45000")
    assert is_correct("notice_period", "1 month", "1 months")
    assert not is_correct("parties", "Bilal Shinwari; Kamran Yousaf", "Kamran Yousaf; Bilal Shinwari")
    assert is_correct("renewal_terms", None, None)
    assert not is_correct("renewal_terms", "automatic", None)


def test_model_answers_are_saved_and_reused(tmp_path, monkeypatch):
    calls = []
    answer = baseline.extract("nothing here")
    monkeypatch.setattr(pipeline, "CACHE", tmp_path)
    monkeypatch.setattr(pipeline.llm, "ask_gemini", lambda text: calls.append(text) or answer)
    document = Document(["some contract"])
    first = pipeline.extract(document, "gemini")
    assert pipeline.extract(document, "gemini") == first and len(calls) == 1
    pipeline.extract(Document(["another contract"]), "gemini")
    assert len(calls) == 2


def test_every_sample_has_answers():
    answers = json.loads((SAMPLES.parent / "answers.json").read_text())
    assert sorted(answers) == sorted(p.stem for p in SAMPLES.glob("*.pdf"))
    assert all(set(a) == set(Extraction.model_fields) - {"obligations", "deadlines"} for a in answers.values())
