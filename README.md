# ContractIQ

ContractIQ reads a residential rental agreement (PDF) and shows its key terms, deadlines and duties in plain language. Every answer comes with the contract's own words, and the app checks that those words really are in the contract.

It is for tenants and small landlords who sign agreements without a lawyer. It is a reading aid, not legal advice.

## Run it

You need Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
streamlit run app.py
```

The app works straight away with the rules-only reader. To turn on the AI reader, create a free Gemini API key in [Google AI Studio](https://aistudio.google.com/) and put it in `.env`. Never commit `.env`.

Google may use text sent on the free tier to improve its products, so use only the sample agreements or invented ones.

## How it works

1. `pdf_text.py` reads the text of each page.
2. `llm.py` sends the text to a language model, which must reply in a fixed structure (`schema.py`): a value and an exact quote for each of eight terms, plus duties and deadlines.
3. `verify.py` searches the contract for every quote. A match shows "Quote found" and the page number. A quote that is not there is flagged "Quote not in contract". A term the contract does not mention shows "Not found".
4. `app.py` shows the result.

`baseline.py` does the same job with regular expressions and no AI, so there is something to compare the model with.

AI answers are saved in `.cache/`, so reading the same contract again is free and works offline. The AI answers from the test below are in `data/saved_answers/`, so the samples open at once. To force a fresh answer, delete that folder and `.cache/`. The free Gemini tier allowed 20 requests a day per model when this was tested on 25 December 2026.

## Results

Ten invented agreements with eight terms each give 80 answers to check.

| Method | Correct, all 10 | Correct, 2 held-out contracts |
| --- | --- | --- |
| Rules only | 55 of 80 (69%) | 6 of 16 |
| AI (`gemini-helium`) | 79 of 80 (99%) | 16 of 16 |

All 76 quotes the AI gave were found in the contracts. Its one miss: sample 03 says no deposit was taken, and the AI answered 0 where the answer key has a blank.

Repeat the test with:

```bash
python evaluate.py baseline
python evaluate.py gemini
python -m pytest
```

The held-out contracts (09 and 10) were not used to adjust the rules. Their mistakes are not printed, so that they stay a fair test.

### What went wrong first

The first AI run (`gemini-4-hydrogen`) scored 45 of 80. Most misses were a wrong format, such as "1 January 2026" instead of 2026-01-01, because the format rules were only in the schema and the model did not follow them there. Putting the rules in the prompt fixed it: on the three contracts repeated with the same model, the score went from 11 to 23 of 24. That model then reached its daily limit, so the full test above uses `gemini-helium`.

## Limits

- English rental agreements with selectable text only. No scans, no Urdu.
- "Quote found" means the quote is in the contract. It does not prove that the answer was read correctly: the rules-only reader had 5 wrong answers with genuine quotes. For example, in sample 04 it reports the original rent and misses a later amendment.
- The test agreements are invented and few, so scores on real contracts may be lower.

## Files

| Path | Purpose |
| --- | --- |
| `app.py` | Web app |
| `contractiq/` | Reading, extraction, quote check, baseline |
| `data/samples/`, `data/answers.json` | Test agreements and correct answers |
| `data/saved_answers/` | AI answers for the test agreements |
| `scripts/make_samples.py` | Recreates the test agreements |
| `evaluate.py`, `results/` | Accuracy test and its output |
| `tests/` | Automated tests |

To use Claude instead of Gemini, set `ANTHROPIC_API_KEY` in `.env` and run `python evaluate.py claude`. This is a paid API.
