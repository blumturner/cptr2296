# AI Refactoring Recommendation

## Prompt

In membership_report.py, build_membership_report handles member filtering, charge totals, member-line formatting, and printing. Recommend one small, behavior-preserving refactoring focused on extracting member-line formatting into a helper. Include appropriate type hints and a docstring. Explain what existing behavior should remain unchanged. Do not redesign the program or change its public function signature.

## AI Recommendation

Extract the code that formats each member's report line into a separate helper named build_member_line(). The helper should handle the member name, plan, charge, and optional email. Give it type hints and a useful docstring. Then call the helper from build_membership_report().

The report should keep the same filtering, member order, charge calculations, totals, optional email display, and output behavior.

## Decision: Accepted with minor adjustments

I used the recommendation by creating build_member_line() and calling it from build_membership_report(). I kept the existing public function signature so the current test and other existing calls would continue to work.

The existing pytest test still passes, and mypy reports no issues. These results support the change, although the test suite is limited and does not cover every possible input.
