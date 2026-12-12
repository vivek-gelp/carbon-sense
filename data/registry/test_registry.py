from data.registry import DEFAULT_BOUNDARY, boundary_intensities, boundary_vector


def test_every_assumed_boundary_value_has_a_basis():
    reg = boundary_intensities()
    assert len(reg) >= 10
    for name, row in reg.items():
        assert 0 <= row["g_per_kwh"] <= 1200, name
        assert row["basis"], name


def test_unknown_neighbour_gets_the_default():
    assert boundary_vector(["Atlantis", "Serbia"]) == [DEFAULT_BOUNDARY, boundary_intensities()["Serbia"]["g_per_kwh"]]
