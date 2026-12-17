from crud_app.cli import main


def test_cli_full_flow(tmp_path, capsys):
    db = str(tmp_path / "test.db")

    assert main(["--db", db, "add", "Tarea CLI"]) == 0
    assert main(["--db", db, "update", "1", "--done"]) == 0
    assert main(["--db", db, "list"]) == 0
    out = capsys.readouterr().out
    assert "[x] 1: Tarea CLI" in out

    assert main(["--db", db, "delete", "1"]) == 0
    assert main(["--db", db, "list"]) == 0
    assert "Sin tareas" in capsys.readouterr().out


def test_cli_error_returns_1(tmp_path, capsys):
    db = str(tmp_path / "test.db")
    assert main(["--db", db, "get", "5"]) == 1
    assert "no existe" in capsys.readouterr().err
