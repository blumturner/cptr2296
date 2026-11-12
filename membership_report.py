def preview_charge(member, tax_rate):
    amount = member["monthly_fee"]
    if member["plan"].lower() == "gold":
        amount = amount - (amount * 0.10)
    tax = amount * tax_rate
    return amount + tax


def old_money_format(amount):
    return "$" + format(amount, ".2f")


def build_membership_report(members, include_inactive, max_rows, title, show_email, tax_rate, debug):
    # This function creates a report and handles everything needed for reports.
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

                if b == "gold":
                    d = c * 0.10
                else:
                    d = 0

                e = c - d
                f = e * tax_rate
                g = e + f
                total = total + g

                if member["active"] is True:
                    active = active + 1

                line = a + " | " + b + " | $" + format(g, ".2f")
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


SAMPLE_MEMBERS = [
    {"name": "Avery", "plan": "gold", "monthly_fee": 20.0, "active": True, "email": "avery@example.edu"},
    {"name": "Morgan", "plan": "basic", "monthly_fee": 12.0, "active": True, "email": "morgan@example.edu"},
    {"name": "Reese", "plan": "basic", "monthly_fee": 12.0, "active": False, "email": "reese@example.edu"},
]


if __name__ == "__main__":
    build_membership_report(SAMPLE_MEMBERS, False, 10, "October Membership Report", True, 0.08, False)
