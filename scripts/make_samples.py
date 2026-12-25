"""Create the 10 sample agreements (PDF) and the correct answers (JSON).

Every person and address here is invented. Each contract words things differently, and
several contain traps: decoy sums, later amendments, missing fields, lengths instead of end dates.
Contracts 09 and 10 are held out: do not look at their results while tuning rules or prompts.
"""

import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).parent.parent / "data"

GENERAL = [
    "The Tenant shall keep the premises clean and shall hand them back in the same condition, fair wear and tear excepted.",
    "The Tenant shall not sublet the premises or any part of them without the written consent of the Landlord.",
    "The Landlord shall carry out structural repairs, including repairs to the roof, main walls and underground pipes.",
    "The Landlord may inspect the premises at a reasonable hour after giving 24 hours' notice to the Tenant.",
    "The Tenant shall pay the electricity, gas and water bills for the period of occupation and shall keep the paid receipts.",
    "The Tenant shall not store explosive, flammable or unlawful goods on the premises.",
    "Any dispute arising from this agreement shall first be referred to two arbitrators, one named by each side.",
    "This agreement is signed in two copies, and each side keeps one.",
]


def answers(parties, prop, rent, deposit, start, end, notice, renewal):
    return dict(parties=parties, property=prop, monthly_rent=rent, security_deposit=deposit,
                start_date=start, end_date=end, notice_period=notice, renewal_terms=renewal)


SAMPLES = {
    "01_house_hayatabad": ("RENTAL AGREEMENT", [
        "This agreement is made between Mr. Kamran Yousaf (the \"Landlord\") and Mr. Bilal Shinwari (the \"Tenant\").",
        "The Landlord lets to the Tenant the house situated at House 14, Street 6, Phase 3, Hayatabad, Peshawar.",
        "The tenancy commences on 1 January 2026 and ends on 31 December 2026.",
        "The Tenant shall pay a monthly rent of PKR 45,000 on or before the 5th of each month.",
        "The Tenant has paid a refundable security deposit of PKR 90,000, which the Landlord shall return within 15 days of the house being vacated.",
        "Either side may end this agreement early by giving two months' written notice.",
        "This agreement may be renewed by mutual agreement in writing.",
    ], answers("Kamran Yousaf; Bilal Shinwari", "House 14, Street 6, Phase 3, Hayatabad, Peshawar", "45000", "90000", "2026-01-01", "2026-12-31", "2 months", "by agreement")),

    "02_flat_university_town": ("TENANCY AGREEMENT", [
        "Tenancy agreement between Mrs. Shazia Durrani, hereinafter called the Landlord, and Ms. Hira Afridi, hereinafter called the Tenant.",
        "Premises: Flat 3-B, Rose Apartments, University Town, Peshawar.",
        "Term: eleven months starting from 15 February 2026.",
        "Rent is fixed at Rs. 38,500 per month, payable in advance by the 10th of every month. A late fee of Rs. 500 applies for each week of delay.",
        "A sum of Rs. 77,000 is held by the Landlord as security and is refundable when the Tenant leaves, less any damage.",
        "The Tenant may leave before the end of the term after giving 30 days' notice in writing.",
        "At the end of the term this agreement renews automatically for a further eleven months unless either side objects in writing.",
    ], answers("Shazia Durrani; Hira Afridi", "Flat 3-B, Rose Apartments, University Town, Peshawar", "38500", "77000", "2026-02-15", "2027-01-14", "30 days", "automatic")),

    "03_portion_gulbahar": ("RENT DEED", [
        "This rent deed is executed at Peshawar on 20 March 2026.",
        "First party (Landlord): Haji Noor Rehman. Second party (Tenant): Waqas Mehmood.",
        "The first party has agreed to rent out the upper portion of House 221, Gulbahar No. 2, Peshawar to the second party.",
        "Possession shall be given on 01/04/2026, from which date the tenancy runs, and the tenancy shall expire on 31/03/2027.",
        "The second party shall pay Rs. 28,000 every month as rent, before the 7th.",
        "No security deposit has been taken from the second party.",
        "If the second party wishes to vacate early, one month's prior notice is required.",
        "The deed shall not be renewed. A fresh deed is needed if both parties wish to continue.",
    ], answers("Noor Rehman; Waqas Mehmood", "Upper portion of House 221, Gulbahar No. 2, Peshawar", "28000", None, "2026-04-01", "2027-03-31", "1 months", "no renewal")),

    "04_apartment_amended": ("RESIDENTIAL LEASE", [
        "This lease is between Mr. Tariq Jamil Khattak (\"Landlord\") and Mr. Usman Ghani (\"Tenant\").",
        "The property is Apartment 502, City Towers, Warsak Road, Peshawar.",
        "The lease begins on May 1, 2026 and expires on April 30, 2028.",
        "The Tenant agrees to pay rent of PKR 60,000 per month, due on the 1st of each month.",
        "The Tenant shall deposit PKR 10,000 with the building office for the electricity meter. This is separate from the security deposit.",
        "The security deposit is PKR 180,000 and is refundable within 30 days of moving out.",
        "The Tenant may end the lease after the first six months by giving 60 days' written notice.",
        "The Tenant has the option to renew for one further year at a rent ten percent higher.",
        "Amendment agreed before signing: the monthly rent stated above is reduced to PKR 55,000 for the whole of the first year.",
    ], answers("Tariq Jamil Khattak; Usman Ghani", "Apartment 502, City Towers, Warsak Road, Peshawar", "55000", "180000", "2026-05-01", "2028-04-30", "60 days", "tenant option")),

    "05_house_missing_terms": ("HOUSE RENT AGREEMENT", [
        "Agreement between Ms. Farzana Bibi (the \"Landlord\") and Mr. Imran Orakzai (the \"Tenant\").",
        "The Landlord rents out the house located at House 9, Lane 2, Faqirabad, Peshawar.",
        "The tenancy starts on 10 June 2026 and continues until 9 June 2027.",
        "The monthly rent is PKR 32,000, payable by the 10th of each month by bank transfer.",
        "The Tenant has paid a security deposit of PKR 64,000.",
        "The Tenant shall inform the Landlord within 3 days of any leak or electrical fault.",
    ], answers("Farzana Bibi; Imran Orakzai", "House 9, Lane 2, Faqirabad, Peshawar", "32000", "64000", "2026-06-10", "2027-06-09", None, None)),

    "06_words_and_lakhs": ("AGREEMENT OF TENANCY", [
        "Mr. Asad Ullah Marwat, owner (hereinafter the Landlord), lets to Mr. Danish Raza (hereinafter the Tenant) the residence described below.",
        "Residence: Bungalow 7-A, Old Bara Road, Peshawar Cantonment.",
        "The tenancy is for a fixed period of two years with effect from the first day of July 2026.",
        "Monthly rent: Rupees one lakh twenty thousand only (Rs. 1,20,000), to be paid within the first five days of the month.",
        "Security: Rupees three lakh sixty thousand only (Rs. 3,60,000), refundable without interest.",
        "During the first year neither side may end the tenancy. After that, the Tenant may leave on giving three months' notice.",
        "Any extension shall need the consent of both sides and a new rent.",
    ], answers("Asad Ullah Marwat; Danish Raza", "Bungalow 7-A, Old Bara Road, Peshawar Cantonment", "120000", "360000", "2026-07-01", "2028-06-30", "3 months", "by agreement")),

    "07_student_room": ("ROOM RENTAL AGREEMENT", [
        "The Landlord, Mr. Sajid Bangash, and the Tenant, Mr. Hamza Yousafzai, agree as follows.",
        "Room 12 on the second floor of Khyber Student Lodge, Jamrud Road, Peshawar is rented to the Tenant.",
        "The room is let from 1 September 2026 to 30 June 2027.",
        "The Tenant shall pay Rs. 15,500 on the 1st of each month. This covers rent of Rs. 12,000 and a mess charge of Rs. 3,500.",
        "An amount of Rs. 12,000 was taken as security deposit. It will be returned within 7 days of leaving if there is no damage.",
        "The Tenant must give 15 days' notice before leaving. The Landlord must give 30 days' notice before raising the mess charge.",
        "There is no renewal. Students must apply again for the next session.",
    ], answers("Sajid Bangash; Hamza Yousafzai", "Room 12, second floor, Khyber Student Lodge, Jamrud Road, Peshawar", "12000", "12000", "2026-09-01", "2027-06-30", "15 days", "no renewal")),

    "08_yearly_rent": ("LEASE OF RESIDENTIAL PREMISES", [
        "This lease is made on 25 September 2026 between Mrs. Nasreen Gul (the \"Landlord\") and Mr. Fawad Khalil (the \"Tenant\").",
        "The premises are House 88, Sector E-2, Phase 1, Hayatabad, Peshawar.",
        "The lease runs from 1 October 2026 until 30 September 2027.",
        "The total rent for the year is PKR 600,000, payable in twelve equal monthly instalments, each on or before the 3rd of the month.",
        "The Tenant shall lodge a security deposit equal to two monthly instalments, that is PKR 100,000.",
        "Should the Tenant wish to terminate early, ninety (90) days' advance notice in writing must be served on the Landlord.",
        "The lease will be automatically renewed for one year unless notice of non-renewal is given one month before expiry.",
    ], answers("Nasreen Gul; Fawad Khalil", "House 88, Sector E-2, Phase 1, Hayatabad, Peshawar", "50000", "100000", "2026-10-01", "2027-09-30", "90 days", "automatic")),

    "09_heldout_shop_flat": ("TENANCY CONTRACT", [
        "Parties: Mr. Rizwan Akhtar, who owns the flat and is called the Landlord, and Mrs. Saima Wazir, who takes it on rent and is called the Tenant.",
        "The flat is on the first floor of Al-Madina Plaza, Kohat Road, Peshawar.",
        "The Tenant takes the flat for twelve months beginning on 16 November 2026.",
        "In return for the use of the flat the Tenant shall pay the Landlord PKR 41,000 each month, not later than the 8th.",
        "The Landlord holds PKR 82,000 from the Tenant against damage and unpaid bills, to be given back at the end of the tenancy.",
        "Either party wishing to end the contract sooner shall tell the other in writing 45 days beforehand.",
        "When the twelve months are over, the Tenant may continue for another twelve months on the same terms by telling the Landlord in writing.",
    ], answers("Rizwan Akhtar; Saima Wazir", "First floor, Al-Madina Plaza, Kohat Road, Peshawar", "41000", "82000", "2026-11-16", "2027-11-15", "45 days", "tenant option")),

    "10_heldout_house_gaps": ("RENT AGREEMENT", [
        "Rent agreement between Mr. Zahid Mohmand (Landlord) and Mr. Shahzaib Tareen (Tenant) for House 31, Canal View, Charsadda Road, Peshawar.",
        "The Tenant moved in on 5 December 2026, and the tenancy is counted from that date. No closing date has been fixed.",
        "Rent of Rs. 50,000 was first proposed. The parties settled on Rs. 47,000 a month, and that is the rent payable.",
        "The Tenant paid two months' rent, Rs. 94,000 in total, as a refundable deposit.",
        "The Tenant shall give the Landlord one month's notice before vacating.",
        "The Landlord shall repaint the house within 60 days of the start of the tenancy.",
    ], answers("Zahid Mohmand; Shahzaib Tareen", "House 31, Canal View, Charsadda Road, Peshawar", "47000", "94000", "2026-12-05", None, "1 months", None)),
}


def footer(canvas, doc):
    canvas.setFont("Helvetica", 9)
    canvas.drawCentredString(A4[0] / 2, 30, f"Page {doc.page}")


def main():
    styles = getSampleStyleSheet()
    body = styles["BodyText"]
    body.fontSize, body.leading, body.spaceAfter = 12, 19, 10
    for index, (name, (title, clauses, _)) in enumerate(SAMPLES.items()):
        # Mix the general clauses in, so the key facts are not always at the top.
        mixed = clauses[:4] + GENERAL[index % 3:index % 3 + 3] + clauses[4:] + GENERAL[-3:]
        story = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
        story += [Paragraph(f"{n}. {clause}", body) for n, clause in enumerate(mixed, start=1)]
        pdf = SimpleDocTemplate(str(OUT / "samples" / f"{name}.pdf"), pagesize=A4, title=title,
                                topMargin=60, bottomMargin=60, leftMargin=65, rightMargin=65, invariant=1)
        pdf.build(story, onFirstPage=footer, onLaterPages=footer)
    correct = {name: sample[2] for name, sample in SAMPLES.items()}
    (OUT / "answers.json").write_text(json.dumps(correct, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(SAMPLES)} agreements to {OUT / 'samples'}")


if __name__ == "__main__":
    main()
