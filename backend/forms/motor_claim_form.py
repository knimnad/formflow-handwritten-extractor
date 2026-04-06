"""
Motor Claim Form — field schema
================================
Based on the Amana Takaful PLC Motor Claim Form layout.
Each field dict travels all the way to the frontend, so every
key here is reflected as a label + editable input on the preview page.

Field keys:
    key         – unique snake_case identifier (matches AI JSON response key)
    label       – human-readable field title (shown in the UI)
    section     – section header for grouping in the preview
    type        – text | textarea | checkbox | date
    description – extra hint sent to the AI to improve extraction accuracy
"""

MOTOR_CLAIM_FIELDS: list[dict] = [
    # ── Section 1 ────────────────────────────────────────────────────────────
    {
        "key": "name_in_full",
        "label": "Name in Full",
        "section": "1. Participant (Insured) Details",
        "type": "text",
        "description": "Full legal name of the insured/participant person",
    },
    {
        "key": "nic_number",
        "label": "NIC Number",
        "section": "1. Participant (Insured) Details",
        "type": "text",
        "description": "National Identity Card number (e.g. 921423454V)",
    },
    {
        "key": "mobile_no",
        "label": "Mobile No.",
        "section": "1. Participant (Insured) Details",
        "type": "text",
        "description": "Mobile telephone number",
    },
    {
        "key": "residential_no",
        "label": "Residential No. (Res.)",
        "section": "1. Participant (Insured) Details",
        "type": "text",
        "description": "Residential / home telephone number",
    },
    {
        "key": "email",
        "label": "E-mail",
        "section": "1. Participant (Insured) Details",
        "type": "text",
        "description": "Email address",
    },
    # ── Section 2 ────────────────────────────────────────────────────────────
    {
        "key": "vehicle_number",
        "label": "Vehicle Number",
        "section": "2. Vehicle Number",
        "type": "text",
        "description": "Vehicle registration / licence plate number (e.g. NP PD-6495)",
    },
    # ── Section 3 ────────────────────────────────────────────────────────────
    {
        "key": "accident_date",
        "label": "Date of Accident",
        "section": "3. Details of Accident / Loss / Theft",
        "type": "date",
        "description": "Date when the accident occurred (written as Day field, e.g. 05/01/2026)",
    },
    {
        "key": "accident_time",
        "label": "Time of Accident",
        "section": "3. Details of Accident / Loss / Theft",
        "type": "text",
        "description": "Time of accident with am/pm (e.g. 2.50 pm)",
    },
    {
        "key": "accident_place",
        "label": "Place of Accident",
        "section": "3. Details of Accident / Loss / Theft",
        "type": "text",
        "description": "Location / place where the accident occurred",
    },
    # ── Section 4 ────────────────────────────────────────────────────────────
    {
        "key": "driver_name",
        "label": "Driver's Name",
        "section": "4. Driver's Name",
        "type": "text",
        "description": "Full name of the driver at the time of the accident",
    },
    {
        "key": "driving_licence_no",
        "label": "Driving Licence No.",
        "section": "4. Driver's Name",
        "type": "text",
        "description": "Driver's driving licence number (e.g. B1441083)",
    },
    {
        "key": "relationship_to_owner",
        "label": "Relationship to the Owner",
        "section": "4. Driver's Name",
        "type": "text",
        "description": "How the driver is related to the vehicle owner (e.g. Owner, Spouse, Employee)",
    },
    # ── Section 5 ────────────────────────────────────────────────────────────
    {
        "key": "vehicle_usage",
        "label": "Usage of Vehicle at Time of Accident",
        "section": "5. Usage of Vehicle",
        "type": "checkbox",
        "description": (
            "How the vehicle was being used — one checkbox is ticked: "
            "Private, Hiring, or Rent"
        ),
    },
    # ── Section 6 ────────────────────────────────────────────────────────────
    {
        "key": "repairer_name",
        "label": "Name of the Repairer / Garage",
        "section": "6. Repairer & Claim Settlement",
        "type": "text",
        "description": "Name of the garage or repair shop",
    },
    {
        "key": "claim_settlement_to_garage",
        "label": "Claim Settlement to Garage (Yes / No)",
        "section": "6. Repairer & Claim Settlement",
        "type": "checkbox",
        "description": "Whether the claim should be paid directly to the garage (Yes or No checkbox)",
    },
    {
        "key": "claim_settlement_to_insured",
        "label": "Claim Settlement to the Insured (Yes / No)",
        "section": "6. Repairer & Claim Settlement",
        "type": "checkbox",
        "description": "Whether the claim should be paid to the insured person (Yes or No checkbox)",
    },
    {
        "key": "bank",
        "label": "Bank",
        "section": "6. Repairer & Claim Settlement",
        "type": "text",
        "description": "Bank name for the payment",
    },
    {
        "key": "branch",
        "label": "Branch",
        "section": "6. Repairer & Claim Settlement",
        "type": "text",
        "description": "Bank branch name",
    },
    {
        "key": "account_no",
        "label": "Account No.",
        "section": "6. Repairer & Claim Settlement",
        "type": "text",
        "description": "Bank account number",
    },
    # ── Section 7 ────────────────────────────────────────────────────────────
    {
        "key": "police_station",
        "label": "Police Station Where Accident is Reported",
        "section": "7. Police Station",
        "type": "text",
        "description": "Name of the police station where the accident was reported",
    },
    # ── Section 8 ────────────────────────────────────────────────────────────
    {
        "key": "accident_description",
        "label": "Description of How the Accident / Loss / Theft Occurred",
        "section": "8. Accident Description",
        "type": "textarea",
        "description": (
            "Detailed written description of the accident as written by the claimant "
            "(usually a few handwritten sentences at the bottom of the form)"
        ),
    },
]
