from scripts import check_imports, check_readmes


def test_readmes_complete():
    assert check_readmes.problems() == []


def test_imports_one_way():
    assert check_imports.problems() == []
