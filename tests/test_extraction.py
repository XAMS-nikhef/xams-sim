"""Extraction model of a state (state key `extraction`; xamssim.elmap.extraction_curve) and EL maps re-extracted from
another map's liquid field without COMSOL."""
import copy

import numpy as np
import pytest

from xamssim import config, elmap, maps


def _res(spec=None):
    res = config.resolve_state("r900")                          # r900 has NEST + 0.13; tests start from plain NEST
    res.materials = config.with_extraction(res.materials, spec if spec is not None else "nest")
    return res


def test_nest_default_threshold():
    f = elmap.extraction_curve(_res())
    assert f(np.array([1.5]))[0] == 0.0                       # below the NEST threshold (~1.70 kV/cm)
    assert 0.0 < f(np.array([2.2]))[0] < f(np.array([3.0]))[0] <= 1.0


def test_nest_shift_moves_the_curve():
    nest = elmap.extraction_curve(_res())
    moved = elmap.extraction_curve(_res({"model": "nest", "shift_kV_cm": 0.3}))
    e = np.array([1.5, 1.7, 2.0, 2.5])
    assert np.allclose(moved(e), nest(e + 0.3))
    assert moved(np.array([1.6]))[0] > 0.0


def test_table():
    f = elmap.extraction_curve(_res({"model": "table", "E_liq_kV_cm": [1.4, 2.0, 3.0], "eff": [0.0, 0.4, 0.9]}))
    assert np.allclose(f(np.array([1.0, 1.7, 2.5, 5.0])), [0.0, 0.2, 0.65, 0.9])


@pytest.mark.parametrize("spec", ["magic", {"model": "table", "E_liq_kV_cm": [2, 1], "eff": [0, 1]},
                                  {"model": "table", "E_liq_kV_cm": [1, 2], "eff": [0, 1.5]},
                                  {"model": "nest", "offset": 0.1}])
def test_bad_specs_rejected(spec):
    with pytest.raises(ValueError):
        elmap.extraction_curve(_res(spec))


def test_extraction_changes_only_the_el_key():
    a, b = _res().map_keys(), _res({"model": "nest", "shift_kV_cm": 0.2}).map_keys()
    assert a["extraction_el"] != b["extraction_el"]
    assert {k: v for k, v in a.items() if k != "extraction_el"} == {k: v for k, v in b.items() if k != "extraction_el"}


def test_state_key_accepted(tmp_path):
    state = config.load_yaml(config._named("state", "r900"))
    state["extraction"] = {"model": "nest", "shift_kV_cm": 0.25}
    config.check(state, "state", "test")
    mat = config.with_extraction(copy.deepcopy(_res().materials), state["extraction"])
    assert mat["materials"]["liquid_xenon"]["transport"]["extraction"]["shift_kV_cm"] == 0.25


def test_reextracted_from_other_map(tmp_path, monkeypatch):
    for mod in (maps, elmap):
        monkeypatch.setattr(mod, "MAPS", tmp_path)
    monkeypatch.setattr(maps, "MANIFEST", tmp_path / "manifest.json")
    old = _res()
    e_liq = np.array([[1.5, 1.7], [1.9, 2.2]], np.float32)
    d = dict(u=np.array([0.0, 0.025]), ext_eff=elmap.extraction_curve(old)(e_liq), n_el=np.full((2, 2), 100.0),
             t_transit_us=np.full((2, 2), 1.9), e_liq_kV_cm=e_liq)
    rel = f"extraction_el/{old.map_keys()['extraction_el']}/{elmap.FILE}"
    (tmp_path / rel).parent.mkdir(parents=True)
    np.savez(tmp_path / rel, **d)
    maps.register(old, "extraction_el", [rel], producer_version="test")
    new = _res({"model": "nest", "shift_kV_cm": 0.3})
    out = elmap._reextracted_from_other_model(new, log=lambda *a: None)
    assert out is not None
    assert np.allclose(out["ext_eff"], elmap.extraction_curve(new)(e_liq))
    assert np.allclose(out["n_el"], 100.0) and np.allclose(out["t_transit_us"], 1.9)
    other_level = _res()
    other_level.state = {**other_level.state, "liquid_level_mm": 3.0}
    assert elmap._reextracted_from_other_model(other_level, log=lambda *a: None) is None


def test_nest_at_the_liquid_temperature():
    """NEST is evaluated at the state's liquid temperature (saturation at pressure_bar), not NEST's default 177 K; a
    colder liquid gives a lower threshold. The temperature is part of the EL map key."""
    res = _res()
    assert res.materials["materials"]["liquid_xenon"]["temperature_k"] == pytest.approx(172.07, abs=0.05)
    f172 = elmap.extraction_curve(res)
    hot = _res()
    hot.materials["materials"]["liquid_xenon"]["temperature_k"] = 177.0
    f177 = elmap.extraction_curve(hot)
    e = np.array([2.0])
    assert f172(e)[0] == pytest.approx(0.112, abs=0.005) and f177(e)[0] == pytest.approx(0.060, abs=0.005)
    assert res.map_keys()["extraction_el"] != hot.map_keys()["extraction_el"]


def test_el_yield_scale_scales_s2_photons():
    """physics.el_yield_scale multiplies the EL photons per extracted electron (2026-11-23)."""
    pytest.importorskip("fuse")
    import strax
    from xamssim.elmap import QUANTILES
    from xamssim.plugins.extraction import XamsExtractionEL

    def fake_el(u, v, key):
        return {"ext_eff": np.ones(u.shape), "n_el": np.full(u.shape, 100.0),
                "t_q_us": np.broadcast_to(np.linspace(0.1, 1.0, len(QUANTILES)), u.shape + (len(QUANTILES),))}[key]

    dt = strax.time_fields + [(k, np.float32) for k in ("x_obs", "y_obs", "z", "drift_time_mean", "drift_time_spread")] + \
        [("vol_id", np.int16), ("n_electron_interface", np.int32), ("x_cross", np.float32, 16), ("y_cross", np.float32, 16)]
    d = np.zeros(2000, dtype=dt)
    d["z"], d["vol_id"], d["n_electron_interface"] = -2.0, 1, 50
    out = {}
    for scale in (1.0, 0.5):
        p = XamsExtractionEL()
        p.el, p.cos, p.sin = fake_el, 1.0, 0.0
        p.iq = {q: int(np.argmin(abs(QUANTILES - q))) for q in (0.25, 0.5, 0.75)}
        p.rng = np.random.default_rng(1)
        p.config = dict(mesh_pitch_mm=2.6, z_anode_cm=0.9, z_liquid_cm=0.4, el_yield_scale=scale, gate_angle_deg=0.0)
        r = p.compute(d)
        out[scale] = (r["n_s2_photons"].mean(), r["el_photons_per_electron"][0])
    assert out[1.0][1] == pytest.approx(100.0) and out[0.5][1] == pytest.approx(50.0)
    assert out[0.5][0] / out[1.0][0] == pytest.approx(0.5, rel=0.01)


def test_el_averaged_over_crossings():
    """The EL of a cluster is that of its single gate crossings: mean efficiency, light-weighted photons per electron,
    pooled emission times; crossings that do not reach the surface (NaN) do not count (2026-12-23)."""
    pytest.importorskip("fuse")
    from xamssim.elmap import QUANTILES
    from xamssim.plugins.extraction import XamsExtractionEL, pooled_quantiles

    q = QUANTILES * 1000.0                                                     # flat profile, 0 ... 1000 ns
    one = pooled_quantiles(np.tile(q, (3, 16, 1)), np.ones((3, 16)))
    assert np.allclose(one, q, atol=15)                                        # equal crossings: unchanged
    two = pooled_quantiles(np.stack([q, q + 5000 * (QUANTILES > 0)])[None], np.array([[1.0, 0.0]]))
    assert np.allclose(two, q, atol=30)                                        # no light, no weight

    def el(u, v, key):                                                         # left / right half of the cell differ
        right = u > 0
        return {"ext_eff": np.where(right, 1.0, 0.5), "n_el": np.where(right, 100.0, 200.0),
                "t_q_us": np.where(right[..., None], 2.0, 1.0) * QUANTILES}[key]

    d = np.zeros(1, dtype=[("x_obs", "f4"), ("y_obs", "f4"), ("x_cross", "f4", 16), ("y_cross", "f4", 16)])
    d["x_cross"][0] = [0.08] * 4 + [0.18] * 4 + [np.nan] * 8                   # cell 0 ... 2.6 mm, centre 1.3 mm
    p = XamsExtractionEL()
    p.el, p.cos, p.sin, p.config = el, 1.0, 0.0, dict(mesh_pitch_mm=2.6)
    ext, nel, tq = p.at_crossings(d)
    assert ext[0] == pytest.approx(0.75) and ext[0] * nel[0] == pytest.approx(100.0)
    assert 1000 * 0.5 < tq[0][9] < 2000 * 0.5                                  # median between the two profiles
