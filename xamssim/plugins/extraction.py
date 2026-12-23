"""XamsExtractionEL: extraction from the liquid and electroluminescence in the gas, per cluster (plan S5).

From the state's extraction / EL map (xamssim.elmap) at the positions where the cluster's electrons cross the gate
(x_cross, y_cross of drifted_electrons, single points of the cloud -> coordinates (u, v) in the gate-hole cell; the
anode is aligned with the gate). The efficiency is the mean over the crossings, the photons per electron the mean and
the emission profile the pooled profile of the extracted electrons. (Until 2026-12-23 the map was read at the mean
crossing x_obs, y_obs: a cloud over several holes then got the profile of one arbitrary point of the cell, which made
the S2 shape and size change with the cloud size, i.e. with drift time.)
    extracted     binomial(electrons at the surface, extraction efficiency)
    S2 photons    Poisson(extracted x EL photons per electron x el_yield_scale)
    S2 time       drift time + the electron's EL emission profile (quantiles), its width combined with the
                  longitudinal diffusion of the drift
Clusters in the gas (vol_id 3) keep their electrons and emit the part of the EL path that lies above them.
"""
from __future__ import annotations

import numpy as np
import strax
import straxen
from fuse.plugin import FuseBasePlugin

from ..elmap import ELMap, QUANTILES

export, __all__ = strax.exporter()
NQ = len(QUANTILES)
N_POOL = 40                        # points per crossing for the pooled emission profile


def pooled_quantiles(tq, w):
    """Emission-time quantiles of the light of several electrons together: tq (n, K, NQ) = quantiles of each, w (n, K) =
    light of each. Profile of one electron as in waveforms._el_times: linear between the quantiles, 0 at 0 %, last
    slope beyond 95 %."""
    p = np.concatenate([[0.0], QUANTILES, [1.0]])
    q = np.concatenate([np.zeros(tq.shape[:-1] + (1,)), tq, 2 * tq[..., -1:] - tq[..., -2:-1]], axis=-1)
    pp = (np.arange(N_POOL) + 0.5) / N_POOL
    i = np.clip(np.searchsorted(p, pp, side="right") - 1, 0, len(p) - 2)
    f = (pp - p[i]) / (p[i + 1] - p[i])
    t = (q[..., i] * (1 - f) + q[..., i + 1] * f).reshape(len(tq), -1)
    ww = np.repeat(w, N_POOL, axis=1)
    o = np.argsort(t, axis=1)
    t, ww = np.take_along_axis(t, o, 1), np.take_along_axis(ww, o, 1)
    c = (np.cumsum(ww, axis=1) - 0.5 * ww) / np.maximum(ww.sum(axis=1), 1e-30)[:, None]
    return np.array([np.interp(QUANTILES, a, b) for a, b in zip(c, t)]).reshape(len(tq), NQ)


@export
class XamsExtractionEL(FuseBasePlugin):
    """Extracted electrons, S2 photons and the S2 time profile per cluster."""

    __version__ = "0.3.0"
    depends_on = ("drifted_electrons", "microphysics_summary")
    provides = "extracted_electrons"
    data_kind = "interactions_in_roi"
    save_when = strax.SaveWhen.TARGET

    dtype = [
        (("Electrons extracted into the gas", "n_electron_extracted"), np.int32),
        (("S2 (EL) photons produced", "n_s2_photons"), np.int64),
        (("Extraction efficiency, mean over the cluster's gate crossings", "extraction_efficiency"), np.float32),
        (("EL photons per extracted electron", "el_photons_per_electron"), np.float32),
        (("Mean S2 time after the interaction: drift + mean EL emission [ns]", "s2_time_mean"), np.int32),
        (("Width of the S2 of this cluster: 25-75 % of the light, EL profile and diffusion [ns]", "s2_width50"), np.int32),
        (("EL emission-time quantiles of the cluster's electrons, 5 ... 95 % [ns]", "el_time_quantiles"), np.float32, (NQ,)),
    ] + strax.time_fields

    xams_el_map = straxen.URLConfig(type=str, help="extraction / EL map of the state (<data>/maps/extraction_el/<key>/el.npz)")
    gate_angle_deg = straxen.URLConfig(type=(int, float), help="rotation of the gate mesh (geometry.yaml)")
    mesh_pitch_mm = straxen.URLConfig(type=(int, float), help="mesh pitch (geometry.yaml)")
    z_anode_cm = straxen.URLConfig(type=(int, float), help="anode mesh z [cm] (geometry.yaml)")
    z_liquid_cm = straxen.URLConfig(type=(int, float), help="liquid surface z [cm] (gate + liquid level of the state)")
    el_yield_scale = straxen.URLConfig(default=1.0, type=(int, float),
                                       help="factor on the EL photons per extracted electron (run file physics.el_yield_scale)")

    def setup(self):
        super().setup()
        self.el = ELMap(self.xams_el_map)
        a = np.radians(float(self.gate_angle_deg))
        self.cos, self.sin = np.cos(a), np.sin(a)
        self.iq = {q: int(np.argmin(abs(QUANTILES - q))) for q in (0.25, 0.5, 0.75)}

    def cell_uv(self, x_mm, y_mm):
        p = float(self.mesh_pitch_mm)
        xm = self.cos * x_mm + self.sin * y_mm
        ym = -self.sin * x_mm + self.cos * y_mm
        return xm - (np.floor(xm / p) + 0.5) * p, ym - (np.floor(ym / p) + 0.5) * p

    def at_crossings(self, d, block=5000):
        """extraction efficiency, EL photons per extracted electron and emission-time quantiles [ns] per cluster,
        averaged over its gate crossings (none: its own x_obs, y_obs)"""
        ext, nel, tq = np.zeros(len(d)), np.zeros(len(d)), np.zeros((len(d), NQ))
        for i in range(0, len(d), block):
            s = slice(i, i + block)
            x, y = d["x_cross"][s].astype(float), d["y_cross"][s].astype(float)
            ok = np.isfinite(x) & np.isfinite(y)
            none = ~ok.any(axis=1)
            x[none], y[none], ok[none] = d["x_obs"][s][none, None], d["y_obs"][s][none, None], True
            u, v = self.cell_uv(np.where(ok, x, 0.0) * 10.0, np.where(ok, y, 0.0) * 10.0)
            e = np.where(ok, np.nan_to_num(self.el(u, v, "ext_eff").astype(float)), 0.0)
            g = np.nan_to_num(self.el(u, v, "n_el").astype(float))
            ext[s] = e.sum(axis=1) / ok.sum(axis=1)
            nel[s] = (e * g).sum(axis=1) / np.maximum(e.sum(axis=1), 1e-30)
            tq[s] = pooled_quantiles(np.nan_to_num(self.el(u, v, "t_q_us").astype(float)) * 1e3, e * g)
        return ext, nel, tq

    def compute(self, interactions_in_roi):
        d = interactions_in_roi
        out = np.zeros(len(d), dtype=self.dtype)
        out["time"], out["endtime"] = d["time"], d["endtime"]
        if not len(d):
            return out
        ext, nel, tq = self.at_crossings(d)
        nel = nel * float(self.el_yield_scale)
        gas = d["vol_id"] == 3
        ext[gas] = 1.0
        if gas.any():                                                          # only the part of the gap above them
            frac = np.clip((self.z_anode_cm - d["z"][gas]) / (self.z_anode_cm - self.z_liquid_cm), 0, 1)
            nel[gas] *= frac
            tq[gas] *= frac[:, None]
        n = np.maximum(d["n_electron_interface"], 0).astype(np.int64)
        n_ext = self.rng.binomial(n, np.clip(ext, 0, 1))
        out["n_electron_extracted"] = n_ext
        out["n_s2_photons"] = self.rng.poisson(n_ext * np.nan_to_num(nel))
        out["extraction_efficiency"] = ext
        out["el_photons_per_electron"] = nel
        out["el_time_quantiles"] = np.nan_to_num(tq)
        mean_el = np.nan_to_num(tq.mean(axis=1))
        out["s2_time_mean"] = np.round(np.where(gas, 0, d["drift_time_mean"]) + mean_el).astype(np.int32)
        w_el = np.nan_to_num(tq[:, self.iq[0.75]] - tq[:, self.iq[0.25]])
        out["s2_width50"] = np.round(np.sqrt(w_el ** 2 + (1.349 * d["drift_time_spread"]) ** 2)).astype(np.int32)
        return out
