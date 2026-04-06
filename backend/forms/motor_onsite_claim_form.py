"""
Motor Onsite Claim Form — field schema
========================================
Based on the Amana Takaful PLC Motor Onsite Claim Form (WPLK-0093 style).
"""

MOTOR_ONSITE_FIELDS: list[dict] = [
    # ── Header ───────────────────────────────────────────────────────────────
    {
        "key": "sa_no",
        "label": "SA No.",
        "section": "Header",
        "type": "text",
        "description": "Service Assessment number at the top of the form (e.g. 35564)",
    },
    {
        "key": "vehicle_no",
        "label": "Vehicle No.",
        "section": "Header",
        "type": "text",
        "description": "Vehicle registration number (e.g. WPLK-0093)",
    },
    {
        "key": "policy_no",
        "label": "Policy No.",
        "section": "Header",
        "type": "text",
        "description": "Insurance policy number",
    },
    {
        "key": "claim_no",
        "label": "Claim No.",
        "section": "Header",
        "type": "text",
        "description": "Claim reference number",
    },
    {
        "key": "participant_name",
        "label": "Participant Name",
        "section": "Header",
        "type": "text",
        "description": "Full name of the insured participant",
    },
    {
        "key": "tp_no",
        "label": "T/P No.",
        "section": "Header",
        "type": "text",
        "description": "Telephone or third-party number",
    },
    {
        "key": "email",
        "label": "E-mail",
        "section": "Header",
        "type": "text",
        "description": "Email address",
    },
    {
        "key": "postal_address",
        "label": "Postal Address",
        "section": "Header",
        "type": "text",
        "description": "Postal/home address of the participant",
    },
    # ── Accident Details ──────────────────────────────────────────────────────
    {
        "key": "date_of_accident",
        "label": "Date of Accident",
        "section": "Accident Details",
        "type": "date",
        "description": "Date when the accident occurred (e.g. 2025/12/30)",
    },
    {
        "key": "time_of_accident",
        "label": "Time of Accident",
        "section": "Accident Details",
        "type": "text",
        "description": "Time of the accident with AM/PM",
    },
    {
        "key": "place_of_inspection",
        "label": "Place of Inspection",
        "section": "Accident Details",
        "type": "text",
        "description": "Location where the vehicle is inspected (e.g. Unnwaduwa)",
    },
    {
        "key": "time_of_inspection",
        "label": "Time of Inspection",
        "section": "Accident Details",
        "type": "text",
        "description": "Time when the inspection took place with AM/PM",
    },
    {
        "key": "third_party_involvements",
        "label": "Third Party Involvements",
        "section": "Accident Details",
        "type": "text",
        "description": "Vehicle numbers or details of other parties involved in the accident",
    },
    {
        "key": "police_statement_required",
        "label": "1st Statement to Police Required (Yes / No)",
        "section": "Accident Details",
        "type": "checkbox",
        "description": "Is a first police statement required to settle the own-damage claim? (Yes or No checkbox ticked)",
    },
    {
        "key": "vehicle_usage",
        "label": "Use of Vehicle at Time of Accident",
        "section": "Accident Details",
        "type": "checkbox",
        "description": (
            "How the vehicle was used — one checkbox ticked: "
            "Social/domestic, Rent, Hiring, or SLTB Route"
        ),
    },
    {
        "key": "accident_description",
        "label": "Brief Description of Accident & Damages to Vehicle",
        "section": "Accident Details",
        "type": "textarea",
        "description": (
            "Handwritten description of how the accident happened and what damage was caused "
            "(e.g. damage to front bumper, shell, front cabin, head lamp, rear body)"
        ),
    },
    # ── Driver Details ────────────────────────────────────────────────────────
    {
        "key": "driver_name",
        "label": "Name of the Driver",
        "section": "Driver Details",
        "type": "text",
        "description": "Full name of the driver at time of accident",
    },
    {
        "key": "driver_nic",
        "label": "Driver NIC No.",
        "section": "Driver Details",
        "type": "text",
        "description": "Driver's National Identity Card number",
    },
    {
        "key": "ndl_no",
        "label": "NDL No.",
        "section": "Driver Details",
        "type": "text",
        "description": "National Driving Licence number",
    },
    {
        "key": "licence_classes",
        "label": "Licence Classes",
        "section": "Driver Details",
        "type": "text",
        "description": "Driving licence class categories (e.g. B, B1, G, G4)",
    },
    {
        "key": "relationship_to_participant",
        "label": "Relationship to the Participant",
        "section": "Driver Details",
        "type": "text",
        "description": "How the driver is related to the insured participant (e.g. Employee, Owner, Spouse)",
    },
    # ── Financial Details ─────────────────────────────────────────────────────
    {
        "key": "financial_institution_support",
        "label": "Vehicle Purchased with Financial Institution Support (Yes / No)",
        "section": "Financial Details",
        "type": "checkbox",
        "description": "Was the vehicle purchased with a loan or lease from a financial institution?",
    },
    {
        "key": "direct_settlement_to_institution",
        "label": "Advise Direct Settlement to Financial Institution (Yes / No)",
        "section": "Financial Details",
        "type": "checkbox",
        "description": "Should the claim payout go directly to the financial institution?",
    },
    {
        "key": "pre_accident_value",
        "label": "Pre Accident Value of Vehicle (Rs.)",
        "section": "Financial Details",
        "type": "text",
        "description": "Market value of the vehicle before the accident in Sri Lankan Rupees",
    },
    {
        "key": "excesses",
        "label": "Excesses Imposed in the Policy (Rs.)",
        "section": "Financial Details",
        "type": "text",
        "description": "Policy excess amount in Sri Lankan Rupees",
    },
    {
        "key": "agreed_claim_amount",
        "label": "Agreed Amount of Claim (Rs.)",
        "section": "Financial Details",
        "type": "text",
        "description": "Final agreed settlement amount in Sri Lankan Rupees",
    },
    # ── Assessor ──────────────────────────────────────────────────────────────
    {
        "key": "assessor_name",
        "label": "Name of the Assessor",
        "section": "Assessor Details",
        "type": "text",
        "description": "Name of the Amana Takaful assessor who inspected the vehicle",
    },
]
