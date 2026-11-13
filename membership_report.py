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


def format_money(amount: float) -> str:
    """Format a number as currency with two decimal places."""
    return "$" + format(amount, ".2f")


def build_member_line(member: Member, charge: float, show_email: bool) -> str:
    """Create one formatted membership report line."""
    name = member["name"].strip()
    plan = member["plan"].lower()

    line = f"{name} | {plan} | {format_money(charge)}"

    if show_email:
        line = line + " | " + member["email"]

    return line


def build_membership_report(
    members: list[Member],
    include_inactive: bool,
    max_rows: int,
    title: str,
    show_email: bool,
    tax_rate: float,
    debug: bool,
) -> str:
    """Build and display a membership report."""
    if max_rows == 0:
        max_rows = 99999

    lines = [title, "=" * len(title)]
    members_shown = 0
    active_members_shown = 0
    total = 0.0

    for member in members:
        if member["active"] or include_inactive:
            if members_shown < max_rows:
                charge = preview_charge(member, tax_rate)
                total += charge

                if member["active"]:
                    active_members_shown += 1

                line = build_member_line(member, charge, show_email)
                lines.append(line)
                members_shown += 1

    lines.append("Members shown: " + str(members_shown))
    lines.append("Active members shown: " + str(active_members_shown))
    lines.append("Total monthly charges: " + format_money(total))

    report = "\n".join(lines)

    if debug:
        print("Report generated for " + title)

    print(report)
    return report


SAMPLE_MEMBERS: list[Member] = [
    {
        "name": "Avery",
        "plan": "gold",
        "monthly_fee": 20.0,
        "active": True,
        "email": "avery@example.edu",
    },
    {
        "name": "Morgan",
        "plan": "basic",
        "monthly_fee": 12.0,
        "active": True,
        "email": "morgan@example.edu",
    },
    {
        "name": "Reese",
        "plan": "basic",
        "monthly_fee": 12.0,
        "active": False,
        "email": "reese@example.edu",
    },
]


if __name__ == "__main__":
    build_membership_report(
        SAMPLE_MEMBERS, False, 10, "October Membership Report", True, 0.08, False
    )
