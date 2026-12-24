from sharpe_dashboard.cli import main


def test_demo_prints_the_ranking_and_saves_a_report(capsys, tmp_path):
    output = tmp_path / "out.html"
    assert main(["--demo", "--output", str(output)]) == 0
    assert "STEADY ranks first" in capsys.readouterr().out
    assert output.exists()


def test_errors_are_short(capsys):
    assert main(["--stocks", "INFY"]) == 1
    assert capsys.readouterr().err.startswith("error: Pick between")
