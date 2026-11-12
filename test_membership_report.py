from membership_report import SAMPLE_MEMBERS, build_membership_report


def test_report_contains_active_member_and_total(capsys):
    report = build_membership_report(
        SAMPLE_MEMBERS, False, 10, "Test Report", False, 0.08, False
    )
    capsys.readouterr()
    assert "Avery | gold | $19.44" in report
    assert "Morgan | basic | $12.96" in report
    assert "Reese" not in report
    assert "Total monthly charges: $32.40" in report
