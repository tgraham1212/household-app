import household


def test_package_has_version():
    assert household.__version__.count(".") == 2
