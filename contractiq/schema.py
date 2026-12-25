"""The shape of a result. The language model and the baseline both return an Extraction."""

from typing import Literal

from pydantic import BaseModel, Field

FIELDS = {
    "parties": "Parties",
    "property": "Property",
    "monthly_rent": "Monthly rent",
    "security_deposit": "Security deposit",
    "start_date": "Start date",
    "end_date": "End date",
    "notice_period": "Notice period",
    "renewal_terms": "Renewal terms",
}


class FieldResult(BaseModel):
    value: str | None = Field(description="The normalised answer, or null if the contract does not say.")
    quote: str | None = Field(description="Exact words copied from the contract that support the value, or null.")


class Obligation(BaseModel):
    party: Literal["Tenant", "Landlord"]
    duty: str = Field(description="The duty in one short plain-English sentence.")
    quote: str = Field(description="Exact words copied from the contract.")


class Deadline(BaseModel):
    what: str = Field(description="What has to happen, in a few words.")
    when: str = Field(description="When, for example 'by the 5th of each month' or 'within 30 days of moving out'.")
    quote: str = Field(description="Exact words copied from the contract.")


class Extraction(BaseModel):
    parties: FieldResult = Field(description="'<landlord name>; <tenant name>', names only, no titles.")
    property: FieldResult = Field(description="The address of the rented property.")
    monthly_rent: FieldResult = Field(description="Rent for one month at the start of the tenancy, digits only.")
    security_deposit: FieldResult = Field(description="Refundable security deposit, digits only.")
    start_date: FieldResult = Field(description="First day of the tenancy, YYYY-MM-DD.")
    end_date: FieldResult = Field(description="Last day of the tenancy, YYYY-MM-DD. Work it out if only a length is given.")
    notice_period: FieldResult = Field(
        description="Notice a tenant must give to end the tenancy early, as '<number> days' or '<number> months'."
    )
    renewal_terms: FieldResult = Field(
        description="Exactly one of: 'automatic', 'by agreement', 'tenant option', 'no renewal'. Null if not mentioned."
    )
    obligations: list[Obligation] = Field(description="The main duties of each side.")
    deadlines: list[Deadline] = Field(description="Recurring or conditional deadlines, not the start or end date.")
