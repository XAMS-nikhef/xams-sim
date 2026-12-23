# Simulation chain

The event chain after Geant4: energy deposits → clusters → quanta (photons, electrons) per cluster. It runs as a strax
context with the micro-physics plugins of [fuse](https://github.com/XENONnT/fuse) and our own input plugin; every
setting comes from the run file and what it points to. Later steps of the [roadmap](xams_sim_plan.md) (drift,
extraction, light, waveforms) add plugins to the same context.

```bash
xamssim particle config/runs/cs137_r900_001.yaml             # Geant4 first -> <data>/g4/cs137_r900_001/
xamssim maps --state r900 --export field                      # once per state: the field map (below)
xamssim chain config/runs/cs137_r900_001.yaml --target quanta # -> <data>/strax/
```

`--target` is the last product: `geant4_interactions`, `clustered_interactions`, `quanta`, `drifted_electrons`,
`extracted_electrons` (= `s2_photons`), `photoelectrons` (S1 and S2 per channel), `events` (one row per decay) or
`raw_records` (digitizer output, for amstrax). Without it the chain
stops at the run's `stop_after`, or at the last product implemented so far. `--g4 DIR` reads Geant4 output from
somewhere other than `<data>/g4/<run name>/` (e.g. the output of another run file with the same Geant4 settings).
`--lifetime-us T` sets the electron lifetime for a state without a measured one (it overrides the state and is part
of the lineage).

## Plugins

| product (strax data type) | plugin | does |
|---|---|---|
| `geant4_interactions` | `XamsG4Input` (`xamssim/plugins/input.py`) | reads `deposits.*` and builds fuse's input table; events on a timeline at `source_rate_hz` |
| `clustered_interactions` | fuse `LineageClustering` + `MergeLineage` (or `FindCluster` + `MergeCluster`) | groups deposits into clusters, each with one NEST interaction type |
| `volume_properties`, `interactions_in_roi` | `XamsVolumeProperties`, `XamsVolumeSelection` (`xamssim/plugins/volumes.py`), fuse `DefaultSimulation` | volume of each cluster (from the drift map) and its xenon density; clusters outside the volumes are dropped |
| `electric_field_values` | `XamsElectricField` (`xamssim/plugins/field.py`) | \|E\| at the cluster position (x, y, z) from the state's 3D field map |
| `drifted_electrons` | `XamsElectronDrift` (`xamssim/plugins/drift.py`) | electrons at the liquid surface (end point and lifetime from the drift map), drift time and its spread, position at the gate |
| `extracted_electrons` | `XamsExtractionEL` (`xamssim/plugins/extraction.py`) | extracted electrons, S2 (EL) photons, S2 time and width per cluster, from the extraction / EL map at the gate-hole position |
| `s1_photoelectrons` | `XamsS1Light` (`xamssim/plugins/light.py`) | S1 photoelectrons per channel per cluster: NEST photons spread over the channels with the S1 light map at (x, y, z) |
| `s2_photoelectrons` | `XamsS2Light` (`xamssim/plugins/light.py`) | S2 photoelectrons per channel per cluster: S2 photons spread over the channels with the S2 pattern map at the gate crossing |
| `peak_areas` | `XamsSensorResponse` (`xamssim/plugins/sensors.py`) | S1 and S2 area per channel [PE]: double-PE (PMTs), crosstalk (SiPMs), single-PE area resolution (detector `sensors.yaml`) |
| `xams_events` | `XamsEvents` (`xamssim/plugins/sensors.py`) | one row per decay: S1, main and alternative S2, AFT, drift time, position, u, v, cS1, cS2 |
| `xams_raw_records`, `xams_raw_records_sipm` | `XamsRawRecords` (`xamssim/plugins/rawrecords.py`, `xamssim/waveforms.py`) | simulated V1725 / redax records: waveforms per channel, self-trigger, 110-sample records (PMTs; SiPMs) |
| `quanta` | fuse `NestYields` | NEST photons / electrons / excitons with the local field and density |
| `microphysics_summary` | fuse `MicroPhysicsSummary` | all of the above in one table per cluster |

The input plugin changes only the reading: positions mm → cm, the particle and process codes back to names, and the
Geant4 11 process name `RadioactiveDecay` → `RadioactiveDecayBase` (the name fuse's lineage clustering looks for).

## Settings from the configuration

| option | value | from |
|---|---|---|
| `z_liquid_cm` | gate z + liquid level (liquid / gas boundary) | `geometry.yaml` + state (`liquid_level_mm`) |
| `r_field_cage_cm` | inner radius of the PTFE cylinder (3.1 cm) | `geometry.yaml` (`ptfe_cylinder`) |
| `density_liquid_g_cm3`, `density_gas_g_cm3` | liquid / gas xenon density | `materials.yaml` |
| `xams_efield_map` | `<data>/maps/field/<key>/efield_xyz.npz` | map registry, state's field key |
| `xams_drift_map` | `<data>/maps/drift/<key>/drift_xyz.npz` | map registry, state's drift key |
| `electron_lifetime_us` | electron lifetime in the liquid | state (`electron_lifetime_us`; needed for `drifted_electrons`) |
| `diffusion_longitudinal_cm2_s`, `diffusion_transverse_cm2_s` | diffusion of electrons in the liquid | `materials.yaml` (`liquid_xenon.transport`) |
| `xams_el_map` | `<data>/maps/extraction_el/<key>/el.npz` | map registry, state's extraction / EL key (needed for `extracted_electrons`) |
| `xams_s1_map`, `xams_s2_map` | `<data>/maps/s1_light/<key>/s1.npz`, `s2_pattern/<key>/s2.npz` | map registry, state's light key (needed for `photoelectrons`) |
| `gate_angle_deg`, `mesh_pitch_mm`, `z_anode_cm` | gate-hole lattice (anode aligned), anode position | `geometry.yaml` |
| `nest_er_yields_parameters`, `nest_nr_yields_parameters`, `nest_width_parameters` | `-1`, `-1`, `{}` (NEST defaults) | fixed |
| clustering, `source_rate` | run file `physics` block | below |

Four volumes inside the field cage (r < 3.1 cm), taken from the **drift map** of the state: where the electrons of a
cluster go decides its region (`XamsVolumeProperties`; fuse's own volume plugins, named after XENONnT, are not used).
Ids 1–3 are the ids fuse uses.

| volume (`vol_id`) | cluster in ... whose electrons ... | density |
|---|---|---|
| 1 drift region | the liquid; cross the gate to the surface, or end on the PTFE wall / a SiPM | liquid |
| 2 below cathode | the liquid; drift down to the bottom screen | liquid |
| 3 gas | the gas (above the surface) | gas |
| 4 above gate | the liquid; reach the surface without crossing the gate | liquid |

NEST makes electrons for every cluster; `XamsElectronDrift` decides how many reach the surface. Xenon outside the field
cage is in no volume: those clusters are dropped.

## Drift map and drift

**Cloud splitting:** a cluster's electrons follow their own field lines and diffuse sideways, so a cloud across a
boundary between field lines that reach the surface and field lines that end on a SiPM or the wall is split.
`XamsElectronDrift` reads the map at `cloud_samples` points around the cluster (Gaussian, σ = √(track² + 2Dt), D_T in
x, y, D_L in z, t = the cluster's drift time); the fraction f that reaches the surface multiplies the survival
(`surface_fraction`), and drift time and gate crossing are averaged over those points. Sept: 8.5 % of the clusters are
split; photopeak cS2 0.30 → 0.375. The mean gate crossing also sets the S2 position: a cloud wider than the focused
bundle of one gate hole (~0.26 mm) reaches several holes, and its mean lands between them, which washes out the
mesh-hole lattice in the S2 positions (coherence at the gate 0.21 with 16 samples vs 0.79 with `cloud_samples: 1`,
state ma). The cloud size (track σ, D_T) is not fitted yet; see [Physics of the chain](physics.md#drift-in-the-liquid).

```bash
xamssim maps --state r900 --export cells                          # once per state: gate and cathode cell fields (licence)
xamssim maps --state r900 --export drift                          # once per state, ~1 h (0.25 mm grid), composite field
xamssim chain <run> --target drifted_electrons
```

The drift map is a look-up table made once per state (`xamssim/driftmap.py`, ~1 h: 0.37 ms per track, ~8.4 M
tracks): from every point of a 0.25 × 0.25 × 0.5 mm grid (x, y, z) inside the field cage one test electron is moved against the **composite field** (0.1 mm steps,
0.02 mm within 1 mm of a mesh; drift velocity v(\|E\|) of the liquid from NEST) until it reaches the liquid surface
(`surface`), the bottom screen (`bottom`), the PTFE wall (`wall`), a SiPM opening (`sipm`) or a mesh bar (`mesh`);
points in the gas are `gas`. The composite field is the full-TPC 3D map (meshes as solid discs) with, near the gate
and the cathode, the field of the real etched mesh from the mesh-cell models (`xamssim maps --export cells`), tiled
over the mesh with its rotation and hole pattern: E = E_cell + (E_full − cell average), the bracket taken just outside
the foil. So the hole structure sits on top of the large-scale field, and focusing through the gate holes, the layer
above the cathode pulled down through its holes and losses on the bars follow from the field. Stored per point: end code, drift time to
the surface, where it crosses the gate, path length. In the chain each cluster takes the values of its grid point
(drift time and gate position shifted to the exact position; with `cloud_samples` > 1 the mean over the cloud, above);
lifetime (binomial with exp(−t/τ)) and diffusion (σ_t from D_L, σ_xy from D_T) act statistically. `drifted_electrons`:
`n_electron_interface`, `drift_time_mean`, `drift_time_spread` [ns], `x_obs`, `y_obs` (at the gate) [cm],
`xy_spread`, `drift_end`, `survival`, `x_cross`, `y_cross` (gate crossings of 16 single points of the cloud) [cm]. Not in the map: time-dependent fields (charge-up).

**Grid:** 0.25 mm in x, y since 2026-11-20 (PR #49; was 1 mm). The catchment of each gate hole (pitch 2.6 mm) needs a
fine start grid: at 1 mm the hole of a start point was decided at ±0.5 mm and the catchments came out 2.3 and once
3.45 mm wide instead of 2.6 mm; at 0.25 mm 2.55–2.85 mm. The grid is part of the drift key (maps made before keep
their key "grid 1 x 1 x 0.5 mm").

## Extraction and electroluminescence

```bash
xamssim maps --state r900 --export el                             # once per state (gate + anode cell model, licence)
xamssim chain <run> --target extracted_electrons
```

The extraction / EL map (`xamssim/elmap.py`) comes from the stack cell model of the state (gate, liquid surface,
anode, top screen; real etched meshes, anode aligned with the gate). Electrons start on a 0.025 mm grid over one
quarter of a gate-hole cell just above the liquid surface and are tracked through the gas to the anode bars. Per
start point: the **extraction efficiency** from the field just below the surface (NEST `CalculateG2`, moved along
the liquid field by the state's `extraction: {model: nest, shift_kV_cm: 0.13}`, at the state's liquid temperature;
fit 2026-11-21, geometry v8), the **EL photons per
electron** along the path (140 E[kV/cm] − 116 p_eq[bar] per cm,
Monteiro et al. 2007; p_eq = the pressure at 293 K with the density of the gas), the **transit time** with the gas
drift velocity and the **emission-time quantiles** (5 … 95 % of the electron's light). `XamsExtractionEL` reads
the map at 16 gate crossings per cluster (`x_cross`, `y_cross` of `drifted_electrons`: single points of the electron
cloud, in the gate-hole lattice) and uses the mean efficiency, the mean photons per extracted electron and the pooled
emission profile (until 2026-12-23: the values at the mean crossing `x_obs`, `y_obs`, which made the S2 shape depend
on the cloud size). Then
extracted = binomial(electrons at the surface, efficiency), S2 photons = Poisson(extracted × photons per electron),
S2 time = drift time + emission, `s2_width50` = 25–75 % of the cluster's light (EL profile and diffusion). Clusters
in the gas keep their electrons and emit the part of the path above them. Gas transport in `materials.yaml`
(`gas_xenon.transport`): the drift velocity v(|E|) and the diffusion D_L, D_T from PyBoltz (Magboltz) at 1118 Torr,
172.3 K, 0.1–7 kV/cm, not tuned (`drift_velocity_table`, `diffusion_table`).

**Gas diffusion (EL model v3, PR #50, 2026-11-20):** from every start point 64 electrons random-walk along the field
(each 0.01 mm step a Gaussian displacement √(2 D Δt), D_L along and D_T across the field); the map holds their mean
photons and transit and the quantiles of their pooled emission times. Without it all electrons focused into the
gate-hole centre ran into the field null in the aligned anode hole above it: an EL gap of 0.5–0.9 µs and a sharp
burst at the bar edge, which amstrax split off as a separate peak (not seen in data). All EL keys changed with v3.
Physics and numbers: [Physics of the chain](physics.md#the-el-map-gas-transport-and-gas-diffusion).

## Light: photoelectrons per channel

```bash
xamssim maps --state r900 --export light                          # once per light key (Geant4 optical, ~5 min, 8 cores)
xamssim chain <run> --target photoelectrons
```

The light maps (`xamssim/lightmap.py`) come from the Geant4 optical mode with the geometry, the optics of
`materials.yaml` (one value per parameter) and the liquid level of the state. Photons start
uniform in a cylinder of the field-cage radius, isotropic at 178 nm; a photon counts when a sensor detects it (QE of
the PMTs, PDE of the SiPMs, so the map includes the QE). Per bin and channel: detected / emitted.

| map | source | grid |
|---|---|---|
| `s1_light` (`s1.npz`) | the liquid, bottom screen to liquid surface | 2 × 2 × 2 mm (x, y, z) |
| `s2_pattern` (`s2.npz`) | the gas gap, liquid surface to anode, uniform in z | 1 × 1 mm (x, y) |

Channels (`lightmap.CHANNEL_NAMES`): bottom PMT, top-PMT sectors ch1–ch4, the two SiPMs. Bins mostly outside the
cylinder take the value of the nearest bin inside. Both maps are smoothed with a Gaussian of 2 mm in x, y (not in z):
the light pattern changes over ~10 mm, while the raw bins are noisy (S2 at 2·10⁷ photons: ~12 % per 1 mm bin and top
sector), and that noise scrambles the small differences between neighbouring gate holes in the top-PMT pattern (u, v).
Defaults: 5·10⁷ S1 and 10⁸ S2 photons (~3 min on 8 cores); they and the smoothing are part of the light key
(`lightmap.MODEL`). Other `--photons-s1`, `--photons-s2` overwrite the map under the same key. Both maps share one key
(geometry, optics, level, model): states that differ only in voltages share them.

`XamsS1Light` and `XamsS2Light` interpolate the map linearly at the cluster (S1: its position; S2: its gate crossing
`x_obs`, `y_obs`) and draw the photoelectrons per channel from a multinomial (the rest undetected). No sensor response
yet (gain, SPE spectrum, double PE: S7) and no photon times (S8).

## Sensors and events

```bash
xamssim chain <run> --target events
```

`XamsSensorResponse` turns the photoelectrons of each channel into an area in PE, as the analysis calibrates it with
the LED single-PE gain: a PMT photoelectron makes a second one with the double-PE probability (VUV light; the LED
calibration has none), a SiPM adds crosstalk, and every PE has a Gaussian area with the channel's single-PE resolution.
The parameters are in `config/detectors/<d>/sensors.yaml` (xams_sr2026_3: SPE resolution from the LED fits of the analysis,
0.51 bottom, 0.37–0.44 top; double-PE 0.2 and SiPM crosstalk 0.05 assumed). Not modelled yet: afterpulses, the
non-linearity of the top PMT under load.

`XamsEvents` makes one row per decay (the fast output at peak level): S1 = all clusters; the main S2 = the clusters
within 0.75 µs drift time of the brightest S2, the alternative S2 = the brightest outside it; area fraction top (PMTs
only), drift time, position at the gate and true z, the top-PMT pattern u, v; cS1 = S1 divided by the relative S1 light
yield at the clusters (S1 map, mean over the drift region = 1), cS2 = S2 divided by the relative S2 light collection
at the gate crossings (S2 map, mean over the gate area = 1), times exp(t/τ). Example cmb50_a36 (2·10⁷ decays):
photopeak cS1 2220 PE (σ/mean 10.7 %), cS2 6.2·10⁴ PE (12.8 %).

## Waveforms and amstrax (S8)

```bash
xamssim chain <run> --target raw_records
```
```python
from xamssim import amstrax_io
st, run_id = amstrax_io.context("<run file>", processing="<analysis>/config/processing.json")
e = st.get_array(run_id, "event_info")          # amstrax, as for data
```

`XamsRawRecords` (`xamssim/waveforms.py`) turns the photoelectrons of every cluster into waveforms per data channel:
S1 photoelectrons one by one (scintillation singlet / triplet, transit-time spread), S2 photoelectrons over 4 ns bins
(drift time with diffusion folded with the EL emission profile); per photoelectron double-PE / crosstalk and the
single-PE area resolution (`sensors.yaml`); area × single-PE gain convolved with the measured single-PE pulse shape,
Gaussian noise, baseline, polarity, 14-bit range. Self-trigger as the DAW firmware: samples above the threshold, 32
samples before the first and `post_samples` after the last crossing, at least 80 samples, overlapping pulses merged;
cut into 110-sample records. PMTs → `xams_raw_records`, SiPMs → `xams_raw_records_sipm`. The DAQ description is the
detector's `daq.yaml` and `spe_templates.npz` (xams_sr2026_3, `daq.yaml`: run 7719 / Science_Rev2.4; baselines, noise, pre / post samples
and pulse shapes measured from raw records of 7719 and the LED runs 7682 / 7723; gains of period P4).

`xamssim.amstrax_io` copies them under amstrax's `raw_records` / `raw_records_sipm` keys into `<data>/amstrax/` and
gives an amstrax context without a run database: channel map, gains, lifetime, drift velocity and gate / cathode drift
times from the simulation, the processing settings (classification, event windows) from the analysis' `processing.json`.
When the simulated records change, all amstrax data of that run are removed first (amstrax's lineage does not see the
raw data). Not modelled: dark counts, afterpulses, baseline drifts, PMT non-linearity.

## Physics options (run file)

```yaml
physics:
  clustering: lineage            # lineage (default) | dbscan
  source_rate_hz: 100            # timeline of the events
  time_threshold_ns: 10          # lineage: new cluster after this time gap
  gamma_distance_threshold_cm: 0 # lineage: keep a gamma's deposits in one cluster within this distance
  brem_distance_threshold_cm: 0  # lineage: the same for bremsstrahlung
  micro_separation_cm: 0.005     # dbscan: cluster size
  micro_separation_time_ns: 10   # dbscan: time window
  production_cut_mm: 0.1         # Geant4 particle mode
  cloud_samples: 16              # drift: points per cluster for the cloud splitting (1: one fate per cluster)
  cloud_track_sigma_mm: 0.2      # drift: ionization-track size for the cloud splitting
  el_yield_scale: 1.0            # extraction / EL: factor on the EL photons per extracted electron (> 0)
  nest: {}                       # NEST settings, see below ({} = NEST's defaults)
```

Unknown keys are rejected. The values above are the defaults (`xamssim.chain.PHYSICS_DEFAULTS`).

`el_yield_scale` multiplies the EL photons per extracted electron of the extraction / EL map (Monteiro et al. 2007 along
the field line) before the Poisson draw of the S2 photons. It is an effective factor: it stands for the EL yield and the
S2 light collection on the PMTs together, which the S2 of the photopeak alone cannot separate from each other (the
extraction efficiency is fixed by the shape of cS2 versus ΔV, see the state's `extraction`). A single-electron gain
measurement would split it. SR-2026.3 (2026-11-23): 0.661 with the PMT detection efficiencies 0.80 / 0.75, from the
anchor on the low-field single Doke line (g1 0.0686, g2_top 0.264).

### NEST settings

The quanta step (fuse `NestYields`) uses NEST's default ER / NR models unless the run file sets `physics.nest`:

```yaml
physics:
  nest:
    widths: {A_ER: 0.11}         # recombination / Fano width parameters by name (NEST NRERWidthsParam)
    er_yields: -1                # ER yields parameters (BetaYieldsGR): -1 = NEST's, or a list of 10
    nr_yields: -1                # NR yields parameters: -1 = NEST's, or a list of 12
```

Width names with the defaults of nestpy 2.0.6 (`nestpy.NESTcalc(...).default_NRERWidthsParam`; fuse's code comment
says 0.096452 for `A_ER`, the installed value is 0.046452): `fano_ions_NR` (0.4), `fano_excitons_NR` (0.4), `A_NR`
(0.04), `xi_NR` (0.50), `omega_NR` (0.19), `skewness_NR` (2.25), `fano_ER` (1, multiplier; < 0 field dependent), `A_ER`
(0.046452), `omega_ER` (0.205), `xi_ER` (0.45), `alpha_skewness_ER` (−0.2).

`A_ER`, `omega_ER`, `xi_ER`, `alpha_skewness_ER` describe the **recombination fluctuations of electronic recoils**:
beyond binomial statistics, the fraction of electrons that recombine varies from event to event as a (skewed)
Gaussian in the recombination probability r with amplitude `A_ER`, centred at `xi_ER` with width `omega_ER`. They
change the widths of S1 and S2 at fixed energy and their anti-correlation, not the mean yields. The yield parameters
(`er_yields`, `nr_yields`) change the mean light / charge yields.

Without a simulation, `xamssim nest` shows what a setting does: light and charge yield against energy (β-ER, γ-ER,
NR) with the fluctuation bands, at the drift field of states (from their field maps), given fields, or the state and
`physics.nest` of run files, and the Cs-137 photopeak in quanta (photons, electrons, their widths and correlation):

```bash
xamssim nest --state d25 --state d140 --field 23
xamssim nest --state r900 --run runs/a_er_0.08.yaml --types gamma
``` The settings are part of
the run file and so of the run key: another setting is another run (another number). The fast way to study them is the
chain up to the events (`xamssim chain <run> --target events`: quanta → … → cS1 / cS2 of the simulation, no
waveforms); with the waveforms and amstrax (`stbc/submit_production.sh`) they can be compared with data as data.

## Field map

```bash
efield/comsol/run.sh --states r900                # solve the COMSOL model for the state's HV case (~2 min)
xamssim maps --state r900 --export field          # 3D field from the solved model -> <data>/maps/field/<key>/ (~30 s)
```

The export opens the solved model (`efield/comsol/build/XAMS_efield.mph`) through COMSOL's own API (Python package
`mph`; needs the COMSOL licence), picks the solution of the state's HV case by its electrode voltages and evaluates V
and E on a 0.5 mm (x, y, z) grid: x, y ±36 mm, z from the bottom to the top PMT window, in the frame of
`geometry.yaml`. The file `efield_xyz.npz` holds the axes (mm), V (V) and Ex, Ey, Ez (V/cm). `XamsElectricField`
interpolates \|E\| trilinearly; positions outside the grid get the value at its edge.

The full model has the meshes as solid discs: within a few mm of the gate and the cathode the real field (holes)
comes from the mesh-cell models (composite field of the drift map, below). The map is registered under the state's field key (geometry, HV, level,
permittivities), so states with the same inputs share it and any change of an input asks for a new one.

## Output and reading it

strax data in `<data>/strax/`, run id = the name of the run file. Each product is stored under its lineage hash:
plugin versions and tracked settings, including `g4_output_hash` (a content hash of the Geant4 output: the config it
ran with: geometry, materials, source, seed, Geant4 key; the counts; not file paths, run key, state name or
xams-sim version), the map files (their paths hold the map keys), the
lifetime and the transport constants. Changing an option or a map, or Geant4 output of another configuration, makes new data
for exactly the steps it affects; running the same run file again only loads (and `xamssim particle` skips Geant4
when its output is current); the clustering is redone only when the Geant4 output or the clustering settings change. Keep run
file names unique (they also name the Geant4 output folder). When the run file now asks for another Geant4
configuration than the output was made with (`g4_key`: geometry, materials, level, source, events, seed), the chain
warns.

Every chain run also writes a provenance file (`<data>/provenance/<run id>/`, see [Configuration](configuration.md#hashes-and-provenance));
`xamssim show <run>` prints with which parameters the data were made, `--diff` what changed since.

`xamssim list` shows per run which Geant4 output and strax products exist and whether each is current (the lineage
hash the chain gives now for the run file, its state, maps and settings); `xamssim list --prune` lists the old ones
with their size, `xamssim list --delete` removes them after a confirmation (products that cannot be checked and
runs without a run file are never removed); `xamssim list --delete --all --run PATTERN` removes all Geant4 output and
strax products of the matching runs, current ones too (to start a run fresh).

Pre-selection: only decays with a deposit inside the field-cage radius go to the clustering (`preselect_r_max_cm`);
nothing outside it can reach a volume.

```python
from xamssim import chain
st, run_id = chain.context("config/runs/cs137_r900_001.yaml")
s = st.get_array(run_id, "microphysics_summary")     # x, y, z [cm], ed [keV], nestid, vol_id, e_field, photons, electrons
c = st.get_array(run_id, ("clustered_interactions", "volume_properties"))   # all clusters, also outside the volumes
st2, _ = chain.context("config/runs/cs137_r900_001.yaml", time_threshold=100, entry_stop=100000)  # option overrides
```

## Notes

- One xamssim process per run id: `xamssim particle` and `xamssim chain` take a lock (`<data>/locks/<run id>.lock`);
  a second one on the same run stops with "busy". Two processes writing the same strax folder left a product marked
  complete with chunks missing (2026-10-19). A notebook that recomputes (old kernel) does not take the lock.
- fuse 1.6.3 calls `np.in1d`, removed in numpy 2.4. `xamssim.plugins` puts it back as `np.isin` when it is missing.
- fuse reads a whole Geant4 file into memory before it makes chunks (2 × 10⁶ Cs-137 decays, 6 × 10⁶ deposits: fine on
  a laptop). For much larger productions split the Geant4 run (`--events`, `--seed`, `--out`).
- The first chunk starts 10 ns before the first event (`first_chunk_left`). fuse's default (1 ms) gives a negative
  chunk start when the first event is earlier; 0 fails when MergeLineage's energy-weighted cluster time rounds 1 ns
  below the first deposit. Changing it changes the lineage: a notebook kernel started before such a change
  recomputes instead of loading (restart the kernel).
