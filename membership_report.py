from typing import TypedDict


class Member(TypedDict):
    name: str
    plan: str
    monthly_fee: float
    active: bool
    email: str

def preview_charge(member: Member, tax_rate: float) -> float:
    """Calculate a member's monthly charge after discount and tax."""
    amount = member["monthly_fee"]

    if member["plan"].lower() == "gold":
        amount = amount - (amount * 0.10)

    tax = amount * tax_rate
    return amount + tax


def old_money_format(amount):
    return "$" + format(amount, ".2f")


def build_membership_report(
    members: list[Member],
    include_inactive: bool,
    max_rows: int,
    title: str,
    show_email: bool,
    tax_rate: float,
    debug: bool,
) -> str:
    if max_rows == 0:
        max_rows = 99999

    lines = []
    lines.append(title)
    lines.append("=" * len(title))
    shown = 0
    active = 0
    total = 0.0

    # Loop over every member.
    for member in members:
        if member["active"] is True or include_inactive is True:
            if shown < max_rows:
                a = member["name"].strip()
                b = member["plan"].lower()
                c = member["monthly_fee"]

                charge = preview_charge(member, tax_rate)
                total = total + charge

                if member["active"] is True:
                    active = active + 1

                line = a + " | " + b + " | $" + format(charge, ".2f")
                if show_email is True:
                    line = line + " | " + member["email"]
                lines.append(line)
                shown = shown + 1

    # print(members)
    lines.append("Members shown: " + str(shown))
    lines.append("Active members shown: " + str(active))
    lines.append("Total monthly charges: $" + format(total, ".2f"))
    report = "\n".join(lines)
    if debug:
        print("Report generated for " + title)
    print(report)
    return report


SAMPLE_MEMBERS: list[Member] = [
    {"name": "Avery", "plan": "gold", "monthly_fee": 20.0, "active": True, "email": "avery@example.edu"},
    {"name": "Morgan", "plan": "basic", "monthly_fee": 12.0, "active": True, "email": "morgan@example.edu"},
    {"name": "Reese", "plan": "basic", "monthly_fee": 12.0, "active": False, "email": "reese@example.edu"},
]


if __name__ == "__main__":
    build_membership_report(SAMPLE_MEMBERS, False, 10, "October Membership Report", True, 0.08, False)
