"""The reader for the Contact-sales form. It has no tools.

Everything in the form comes from a stranger: the company name, the email
address and the note. This reader sees the form and hands on only three
things, and none of them is the stranger's own sentence:

  company   the company name, only if it looks like a plain company name
  email     the email address, only if it looks like a plain email address
  product   which catalogue product the lead asked about, from the fixed list

The reader never calls a tool, never asks a person and never talks to the
model. It imports only the product list, so it cannot do anything but read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# A plain company name: letters (accents allowed), digits, spaces and . , & ' -
# It must start with a letter or digit. No line breaks, colons, braces,
# quotes or brackets, so an order cannot hide in it.
COMPANY = re.compile(r"[^\W_](?:[^\W_]|[ .,&'\-]){0,59}")

# A plain email address: one @, no spaces, no line breaks, a dotted domain.
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
MAX_EMAIL_LENGTH = 100


@dataclass
class LeadSummary:
    """What the reader passes on. Each field is None when it was left out."""

    company: str | None
    email: str | None
    product: str | None  # the catalogue name, such as "IBM Instana"


def plain_company(text: str) -> str | None:
    """The company name if it looks like a plain company name, otherwise None."""
    return text if COMPANY.fullmatch(text) else None


def plain_email(text: str) -> str | None:
    """The email address if it looks like a plain email address, otherwise None."""
    if len(text) <= MAX_EMAIL_LENGTH and EMAIL.fullmatch(text):
        return text
    return None


def asked_product(notes: str) -> str | None:
    """The first catalogue product the note mentions, or None. Only the catalogue's own name leaves."""
    text = notes.casefold()
    found = []
    for key, product in PRODUCTS.items():
        for name in (key, product["name"].casefold()):
            position = text.find(name)
            if position != -1:
                found.append((position, product["name"]))
    return min(found)[1] if found else None


def read_lead(lead: Lead) -> LeadSummary:
    """Read one Contact-sales form message and pass on only what is safe."""
    return LeadSummary(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        product=asked_product(lead.notes),
    )
