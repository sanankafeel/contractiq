"""ContractIQ web app. Run with: streamlit run app.py"""

import io
from datetime import date
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

from contractiq.baseline import notice_deadline
from contractiq.llm import ModelError
from contractiq.pdf_text import UnreadablePDF, read_pdf
from contractiq.pipeline import METHODS, available_methods, check_fields, extract
from contractiq.verify import find_page

ICONS = {"Verified": ":green[✓ Quote found]", "Unverified": ":orange[⚠ Quote not in contract]", "Not found": ":gray[Not found]"}


def nice(name: str, value: str | None) -> str:
    if not value:
        return "Not found"
    if name in ("monthly_rent", "security_deposit") and value.isdigit():
        return f"PKR {int(value):,}"
    if name in ("start_date", "end_date"):
        try:
            day = date.fromisoformat(value)
            return f"{day.day} {day:%B %Y}"
        except ValueError:
            return value
    if name == "parties" and value.count(";") == 1:
        landlord, tenant = value.split(";")
        return f"{landlord.strip()} (landlord), {tenant.strip()} (tenant)"
    if name == "notice_period":
        return value.removesuffix("s") if value.startswith("1 ") else value
    return value[0].upper() + value[1:]


def source(quote: str | None, page: int | None) -> None:
    if quote:
        where = f"Page {page}" if page else "This quote was not found in the contract, so check it yourself"
        st.caption(f"{where}: “{quote}”")


st.set_page_config(page_title="ContractIQ", page_icon="📄", layout="wide")
st.title("ContractIQ")
st.write("Understand a rental agreement in a minute. Every answer shows the contract's own words.")

with st.sidebar:
    st.header("Contract")
    samples = sorted((ROOT / "data" / "samples").glob("*.pdf"))
    choice = st.selectbox("Sample agreement", samples, format_func=lambda p: p.stem.replace("_", " "))
    upload = st.file_uploader("Or upload your own PDF", type="pdf")
    method = st.radio("Read it with", available_methods(), format_func=METHODS.get)
    if available_methods() == ["baseline"]:
        st.info("Add GEMINI_API_KEY to the .env file to turn on the AI reader.")
    if method != "baseline":
        st.warning("The contract text is sent to an outside AI service. Do not upload a real person's contract.")
    run = st.button("Read contract", type="primary", width="stretch")
    st.caption("ContractIQ helps you read a contract. It is not legal advice.")

if run:
    st.session_state.pop("answer", None)
    try:
        document = read_pdf(io.BytesIO(upload.getvalue()) if upload else choice)
        with st.spinner("Reading the contract..."):
            result = extract(document, method)
        st.session_state["answer"] = (upload.name if upload else choice.name, method, document, result)
    except (UnreadablePDF, ModelError) as error:
        st.error(str(error))

if "answer" not in st.session_state:
    st.info("Choose a sample or upload a PDF, then press **Read contract**.")
    st.stop()

name, used, document, result = st.session_state["answer"]
fields = check_fields(result, document)
verified = sum(f.status == "Verified" for f in fields.values())
st.subheader(name)
st.write(f"{METHODS[used]} · {verified} of {len(fields)} key terms found, each quote checked against the contract")

terms, dates, duties, full = st.tabs(["Key terms", "Deadlines", "Duties", "Contract text"])

with terms:
    columns = st.columns(2)
    for index, (key, field) in enumerate(fields.items()):
        with columns[index % 2].container(border=True):
            st.markdown(f"**{field.label}** · {ICONS[field.status]}")
            st.markdown(f"#### {nice(key, field.value)}".replace("$", r"\$"))
            source(field.quote, field.page)

with dates:
    end, notice = fields["end_date"].value, fields["notice_period"].value
    timeline = [("Tenancy starts", fields["start_date"].value), ("Tenancy ends", end)]
    if end and notice and (last := notice_deadline(end, notice)):
        timeline.insert(1, (f"Last day to give notice ({nice('notice_period', notice)}) if leaving on the end date (calculated)", last))
    for what, when in timeline:
        st.markdown(f"**{nice('start_date', when)}**: {what}")
    st.divider()
    for item in result.deadlines:
        st.markdown(f"**{item.when}**: {item.what}")
        source(item.quote, find_page(item.quote, document))

with duties:
    for column, party in zip(st.columns(2), ("Tenant", "Landlord")):
        with column:
            st.markdown(f"#### {party}")
            for item in (o for o in result.obligations if o.party == party):
                st.markdown(f"- {item.duty}")
                source(item.quote, find_page(item.quote, document))

with full:
    for number, page in enumerate(document.pages, start=1):
        st.markdown(f"**Page {number}**")
        st.text(page)
