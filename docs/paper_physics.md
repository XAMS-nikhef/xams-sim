# Physics details behind the paper

This page holds the derivations, inputs and checks behind the paper *Detector simulation of a small dual-phase xenon
TPC at the scale of the electrode mesh* (XAMS, in preparation), which summarises them. The paper cites this page in
the version archived with it. The numbers are for the reference state of the paper: detector `xams_sr2026_3`
(geometry v8), state `ma` (data of 2 November 2026, run 7984): anode +2101 V, gate −646 V, cathode −1146 V, bottom
screen −445 V, top screen 0 V, 97 V/cm, 1.49 bar absolute, liquid 4.0 mm above the gate, electron lifetime 1044 µs.
The general description of each step, with how to run it, is [Physics of the chain](physics.md).

Figures: made by `scripts/make_figures.py` of the paper repository from the xams-sim configuration and maps and the
results of the simulation study `simulations/2026-11-19_sr2026_3_t16_t18`.

## Geometry and state

- Five etched stainless-steel meshes, 0.15 mm thick, square holes of 2.45 mm, bars 0.15 mm, pitch 2.6 mm, 456 holes in
  a staircase pattern over a 72 mm aperture: bottom screen (7.8 mm below the cathode), cathode, gate, anode, top
  screen. z = 0 is the mid-plane of the gate; the anode is at z = 9.30 mm (mesh mid-planes; the drawing gives 9.15 mm
  between the facing foil surfaces), the top screen at 18.0 mm. Room-temperature dimensions: the contraction of the
  stack at 172 K is not included.
- Gate and anode have the same orientation, at 29.4° to the anode sectors of the top PMT; their lateral offset was not
  measured and is taken as zero (every anode hole above a gate hole).
- Two 3×3 mm² SiPMs in the PTFE wall at z = −25 mm (bias −900 V) are in the model but not used; at r < 20 mm they
  change the drift field by less than 0.3 % and move drifting electrons by less than 0.12 mm.
- Saturated liquid at 1.49 bar (NIST webbook): 172.07 K, 2.8947 g/cm³; vapour 0.01426 g/cm³. Saturation fixes the
  temperature of the surface (relevant for the extraction); the bulk liquid (drift velocity) is taken at the same
  temperature. The cryostat sensors sit on the cold head and the outside of the vessel and read about 183 K, above the
  boiling point at the measured pressure; they are not used.
- Nominal drift field 96.5 V/cm; the full field model gives 97.0 V/cm at the centre.

## Particle transport and sources

- Geant4 11.3, `G4EmStandardPhysics_option4` (atomic shell structure and fluorescence, bound Compton scattering with
  Doppler broadening, Rayleigh scattering), decay and radioactive decay. Production cut 0.1 mm (about 70 keV for
  electrons in the liquid). Every step with a deposit in the xenon (liquid or gas, inside or outside the field cage)
  is stored with position, time, energy and particle history.
- World outside the outer vessel: vacuum. No laboratory or supports, so γ-rays scattered back from the room are
  missing (the ¹³⁷Cs backscatter peak is at 184 keV).
- Source: an ion at rest in a steel sphere of 1 mm radius, at r = 129 mm, z = −33 mm. The capsule stops the β
  particles; γ- and x-rays reach the TPC through two stainless-steel vessel walls, the vacuum between them, the PTFE
  bucket and the outer liquid. ²²Na: two 511 keV annihilation γ in coincidence with 1275 keV; ⁶⁰Co: 1173 and 1333 keV,
  emitted independently (the weak angular correlation is not modelled). All products of one decay get the decay time.
- Timeline: 1000 decays per second in the source; only decays with a deposit inside the field-cage radius are
  processed. The simulated event rate is far below the measured trigger rate (about 800 Hz with ¹³⁷Cs), so pile-up is
  essentially absent.

## Interaction sites

- Lineage clustering of fuse: a new site at every γ interaction (Compton scattering, photoabsorption, pair production)
  and at every decay product; the set-free electron keeps its δ-rays and charged secondaries; a lineage is also broken
  after 10 ns. No distance threshold: a bremsstrahlung photon or a xenon K x-ray (about 30 keV, absorbed a fraction of
  a mm away, outside the recombination region of the parent) makes its own site; for the S2 it merges with its parent.
- All sites of a γ source are β-ER for NEST (as XENONnT).
- Five detector regions by the end point of the drift: (1) drift region, S1 and S2; (2) below the cathode, S1 only;
  (3) above the gate, S1 and an S2 with almost no drift time; (4) gas, NEST at the vapour density, EL along the part of
  the gap above the site, S1 light from the nearest point of the liquid map (approximation); (5) outer liquid, S1 only
  with its own light map. Field lines ending on the PTFE carry no charge to the surface.

## NEST

NEST gives W = 13.46 eV (74.3 quanta per keV) at 2.8947 g/cm³ and an exciton/ion ratio α = 0.18 above a few tens of
keV. The β-ER charge yield (equation 3 of the paper) has field-independent m₂ = 77.3, m₈ = 4.29, m₉ = 0.334 and, at
the fields of XAMS (NEST defaults):

| F [V/cm] | m₁ | m₃ [keV] | m₄ | m₅ | m₇ [keV] | m₁₀ | Q_y(662 keV) [e⁻/keV] |
|---|---|---|---|---|---|---|---|
| 25 | 7.3 | 0.72 | 1.83 | 55.5 | 94.0 | 0.067 | 32.2 |
| 50 | 9.7 | 0.76 | 1.87 | 53.0 | 88.4 | 0.073 | 35.6 |
| 97 | 14.6 | 0.80 | 2.07 | 48.1 | 78.0 | 0.080 | 40.3 |
| 140 | 17.8 | 0.82 | 2.30 | 44.9 | 69.6 | 0.084 | 43.2 |

- In NEST's parametrisation m₁ + m₅ = N_i/E: the fit function lets all ions escape at very high energy (a property of
  the function, not a physical statement). A density correction and the Zürich/EXO charge factor together multiply
  Q_y by 1.003.
- For E ≫ m₇ the last bracket is ≈ 1 − (E/m₇)^(−m₈·m₁₀): at 662 keV and 97 V/cm 52 % of the step for m₁₀ = 0.080,
  48 % for the XAMS value 0.0706.
- Data (single Doke line of the low-field analysis): 38.5 photons and 34.5 electrons per keV at 97 V/cm; 49.9 and 23.3
  at 25 V/cm; 34.7 and 38.2 at 140 V/cm.
- Fluctuations: N_q Gaussian with Fano factor 1 (3000 draws at 662 keV give 1.03; irrelevant for the resolution), ions
  binomial, escaping electrons (skew-)Gaussian with σ² = r(1−r)N_i + ω²N_i², ω a skew-Gaussian function of the
  escaping-electron fraction with maximum A_ER = 0.0465 below about 300 V/cm. Photons and electrons fluctuate by 7.2
  and 6.1 % at 662 keV and 97 V/cm, their sum by 0.46 %, correlation −0.99.
- NEST is called per site with the local |E| from the 3D field map (floor 0.01 V/cm); sites outside the field cage
  get their small local field too (S1 only). At zero field all ER sites use the γ-ER model.

![NEST yields](img/paper/nest.png)

*(a) Mean NEST yields of a 662 keV deposit vs field (β-ER used, γ-ER for comparison) with the measured yields of the
¹³⁷Cs photopeak at the five XAMS fields. (b) Photons and electrons of 3000 simulated 662 keV sites at 97 V/cm.*

## Electric field

- Full TPC: COMSOL, 3D model of the inside of the grounded inner vessel from the same geometry description as
  Geant4, meshes as solid conducting discs; ε_r = 1.96 (liquid), 1.00 (gas), 2.1 (PTFE). On the axis: 0.90 kV/cm
  between bottom screen and cathode (electrons drift down), 97 V/cm in the drift region; above the gate the
  parallel-plate values E_gas^pp = ΔV/(d_g + d_l/ε_r) = 3.74 kV/cm, E_liq^pp = 1.91 kV/cm (ΔV = 2.747 kV, d_l = 4.0 mm,
  d_g = 5.30 mm). Above the anode the field reverses (top screen at 0 V).
- Mesh cells: a quarter of one periodic cell with mirror-symmetric walls (exact for an infinite mesh), real square
  bars. Gate cell, cathode cell, and the stack cell (gate, surface, anode, top screen). The drift-side boundary imposes
  the field, not a potential, so that the leakage of the strong field through the holes is computed correctly.
- Composite field (equation 4 of the paper): the cell field tiled with the rotation and hole pattern of the mesh, plus
  the difference between the full field and the cell average at that height, evaluated just outside the foil.
- Leakage: a mesh between two fields acts as a plane displaced by δ into the weaker field. For parallel wires of radius
  a and pitch p (Bunemann et al. 1949) δ = (p/2π)·ln(p/2πa) = 0.64 mm for p = 2.6 mm and a ≈ 0.09 mm (equivalent radius
  of a 0.15 mm square bar); a crossed mesh screens better, about 0.3 mm. Each mesh costs δ·ΔE. In the stack cell the
  field is 3.48 kV/cm just above and 1.78 kV/cm just below the surface, uniform over the cell to better than 0.1 %. The
  effective voltage E_gas·(d_g + d_l/ε_r) = 2.556 kV is 0.191 kV below the applied 2.747 kV, an effective δ ≈ 0.25 mm
  summed over gate and anode. Most of it is lost at the anode, where the field jumps from 3.48 kV/cm below to about
  2.4 kV/cm in the opposite direction above.

![Field](img/paper/field.png)

*(a) Field along the TPC axis, full model. (b) Field near the gate in the mesh-cell model through a hole centre, over
a bar and over a bar crossing; grey: the foil.*

## Focusing, drift and the electron cloud

- Focusing: flux conservation squeezes one cell (area p²) into a bundle of area fraction E_drift/E_above ≈ 0.04–0.05,
  half-width (p/2)·√(E_drift/E_above) ≈ 0.26–0.30 mm. The bending happens within about 1.5 mm below the gate; tracked
  electrons cross the gate plane within 0.2–0.27 mm of the hole centre. Each hole collects from its catchment, a
  square of one pitch around it.
- Drift velocity: NEST v(|E|, T, ρ) at 172.07 K; drift time t = ∫ds/v along the field line. Measured in XAMS from the
  gate and cathode drift times, v = 51.8 mm/(t_c − t_g), at 25–150 V/cm. Against the nominal field the data are
  14–18 % faster than NEST at 25 V/cm. Leakage: with field jumps of about 1.8 kV/cm above the gate and 0.8 kV/cm below
  the cathode, the gate seen from the drift volume lies about 50 V and the cathode about 25 V above the applied
  voltages, about +5 V/cm on the mean drift field. Against this effective field data and NEST agree within 3 % at all
  fields (data 2–3 % slower above 100 V/cm). At 183 K NEST is slower and the data would be faster at all fields.
- Lifetime: binomial survival exp(−t/τ); τ = 1044 µs, 96 % survive the full 38.5 µs drift.
- Diffusion: D_L = 25 cm²/s, D_T = 55 cm²/s (typical of measurements at a few hundred V/cm). XAMS measures
  D_T = 50.2 ± 1.2 (stat) ± 3.8 (syst) cm²/s at 97 V/cm, with no field dependence between 25 and 140 V/cm (mesh
  paper, with space charge of the cloud). The XAMS S2 widths
  suggest D_L ≈ 20 cm²/s, which would make the S2 width at the cathode 2 % smaller.
- Cloud: σ_xy = √(σ_track² + 2·D_T·t), σ_z = √(σ_track² + 2·D_L·t), σ_track = 0.2 mm (estimate, not fitted). Arrival
  time spread σ_t = √(2·D_L·t)/v̄ ≈ 0.33 µs at the cathode at 97 V/cm. σ_xy = 0.68 mm at the cathode.
- Drift map: one test electron per start point on a 0.25 × 0.25 mm² grid moves against the composite field until the
  surface, the bottom screen, the PTFE wall or a bar; stored: end point, drift time, gate crossing. In the event loop
  K = 16 points of the cloud of each site are read; the fraction reaching the surface multiplies the survival
  probability.
- Gate crossing per site: the site is placed at the mean gate crossing of its 16 samples. With σ_xy = 0.3 mm, 72 % of
  the clouds reach more than one hole. Consequences: the lattice is averaged (strength set by the assumed cloud size);
  all electrons share the EL profile of one point in the cell, so the S2-width spread is underestimated, the width
  depends on the cloud size (wider clouds have their mean further from the hole centre, where the gas transit is
  shorter), and the EL-yield variation over the cell adds a site-to-site fluctuation that real clouds do not have. The
  mean of 16 samples also scatters by σ_xy/4.
- Lattice coherence C(k) = |N⁻¹ Σ exp(i k·x_j)|, |k| = 2π/p along a mesh axis: 1 on the lattice, ≈ N^(−1/2) for
  uniform points. Single electrons in the composite field: C = 0.87; gate crossings with the cloud mean: 0.57 at 5 mm
  depth, 0.24 at 45 mm.

![Drift](img/paper/drift.png)

*(a) Drift velocity: NEST at 172.07 K and XAMS data against the effective drift field (grey: at the nominal field).
(b) Cloud size vs drift time; dotted: half the pitch and the half-width of the focused bundle.*

## Extraction

- Model: NEST's extraction efficiency (in E_gas = ε_r·E_liq, temperature dependent), at 172.07 K, moved by s in E_liq.
  At NEST's default 177 K the curve lies about 0.2 kV/cm higher near threshold. The liquid field below the surface is
  uniform over the cell, so all electrons of an operating point have the same efficiency; extracted electrons are
  binomial.
- Fit: nine sets with ΔV 2.75 to about 3.4 kV, E_liq 1.77–2.23 kV/cm, fixed drift field. cS2 = C·ε_ext(E_liq)·
  (140·E_gas − 116·p_eq)·d_g with the stack-cell fields and a free scale C. Result s = 0.118 ± 0.003 (stat) ± 0.016
  (corr) +0.09/−0.03 (gap) kV/cm, χ²/ndf = 13.4/7; unshifted NEST χ² = 985. Errors include 2 % per set; the
  statistical error is not scaled. Systematic: change between two versions of the S2 corrections across the scan; the
  temperature range of the scan runs (172.01–172.16 K) moves s by less than 0.004 kV/cm. Gap: ds/dd_g ≈ 0.22 kV/cm per
  mm; gap known to about 0.15 mm, the narrow simulated S2 widths suggest +0.2–0.4 mm. The stack contraction at 172 K
  would make the gap and s smaller (not estimated). The simulations of the paper use s = 0.134 kV/cm.
- Extraction efficiency at the reference state 0.072 (0.077 with 0.134 kV/cm), 0.24 at the highest anode voltage.
- Checks on the origin: field 0.05 mm below the surface 1.776 kV/cm everywhere in the cell (±0.0001), no local
  enhancement at the crossing point; parallel plates with the 5.30 mm gap: s = 0 (fit bound), χ² = 21.7/7; a floating
  top screen at the anode potential would raise E_liq by only 2.4 %; without a shift the cS2 shape needs 4.95 mm of
  liquid, the S2 widths need 3.9 mm, and at 4.95 mm the simulated S2s would be a quarter too narrow. NEST at 177 K:
  s = 0.207 kV/cm, χ² = 10.3/7, extraction 1.31 times lower in every set. Gap +0.35 mm: s = 0.196 kV/cm.
- Literature fields: Edwards et al. 2018 used a 2D COMSOL model of their wire grids (12 % below parallel plates), Xu et
  al. 2019 also COMSOL; their ε_r = 1.85 instead of 1.96 changes the comparison by about 0.03 kV/cm. Gushchin et al.
  1979 not checked.

## Electroluminescence and gas transport

- Monteiro et al. 2007: dN/dx = (140·E/(kV/cm) − 116·p_eq/bar) photons/cm, with p_eq = ρ_gas/ρ(293.15 K, 1 bar) =
  2.65 bar (the cold vapour is 1.8 times denser than room-temperature gas at the same pressure). Threshold 2.19 kV/cm.
  At 3.48 kV/cm: 180 photons/cm, about 95 per electron over a uniform 5.30 mm gap. Measured at room temperature in
  uniform fields below multiplication; scaling to the cold vapour and use near the bars are assumptions absorbed in the
  EL factor. Photons per site Poisson around electrons × photons per electron.
- PyBoltz (Magboltz in Python) for pure xenon at 1.49 bar and 172.3 K. Check: 1.41 ± 0.04 mm/µs at 500 V/cm, 1.5 bar,
  295 K, against 1.42 ± 0.03 mm/µs measured (Njoya et al. 2020). At 3.5 kV/cm: v = 3.0 mm/µs, D_L ≈ 170 cm²/s,
  D_T ≈ 530 cm²/s; transit about 1.8 µs.
- Random walk, 64 electrons per start point on a fine grid over a quarter gate cell just above the surface:
  Δx = d̂·(ℓ + g∥·√(2·D_L·Δt)) + g⊥·√(2·D_T·Δt), Δt = ℓ/v(|E|), ℓ = 0.01 mm, g standard normal, d̂ = −E/|E|.
  Transverse spread over the transit ≈ 0.44 mm. The map stores extraction efficiency, EL photons per electron, transit
  time and emission-time quantiles per start point; a site reads it at its gate crossing.
- Field null: above the anode the field reverses, so each anode hole has a point with E = 0. Without diffusion an
  electron on the central field line falls below threshold near the null and reaches a bar only after about 0.5 µs:
  split S2s, not seen in the data (none among 800 single-site events). With the random walk no emission profile has a
  gap of more than 0.4 µs.
- EL map with diffusion: focused electrons 106 photons each, cell average 114, range 103–120 (stronger field near the
  bars); transit 2.02 µs at the hole centre, 1.69 µs near a bar crossing.
- S2 profile: w50 ≈ √((t75 − t25)_EL² + (1.349·σ_t)²) (exact only for Gaussians; the paper compares reconstructed
  widths). The emission profile is close to a box of the transit time; w50 is 0.55–0.61 of the transit. The diffusion
  term grows from 0.19 µs at 7 µs to 0.43 µs at 35 µs drift time, which with an EL width of about 1.0 µs should make w50
  rise by about 7 % over this range; at 25 V/cm the measured width grows from 1.1 to 1.6 µs over the drift length.
  Level uncertainty: about 0.15 mm in the gap per 3 % in gas velocity.

![EL yield](img/paper/el_yield.png)

*EL yield at the vapour density of the reference state, with the threshold and the gas field above the surface.*

![Gas transport](img/paper/gas_transport.png)

*PyBoltz drift velocity (a) and diffusion constants (b) at 1.49 bar, 172.3 K; shaded: below 0.5 kV/cm (only near the
field null); dotted: the gas field above the surface.*

![EL map](img/paper/el_map.png)

*EL map over a quarter gate cell (hole centre at the origin, bars at 1.3 mm), with gas diffusion: (a) photons per
extracted electron, (b) transit time, (c) cumulative EL light vs time at three positions.*

## Light, sensors and readout

| input (178 nm) | value | source |
|---|---|---|
| refractive index liquid, gas, PMT window | 1.69, 1.00, 1.60 | Solovov 2004; fused silica |
| PTFE in liquid: reflectivity, specular fraction | 0.95, 0.1 (rest Lambertian) | fit; of the order of Neves 2017 |
| stainless steel (meshes, rings, rims) | 0.20, diffuse | fit |
| copper rings | 0.30, diffuse | assumed |
| Rayleigh length, liquid | 45 cm | fit; 30–60 cm expected |
| absorption length, liquid | 550 cm | not constrained |
| quantum efficiency | 0.33 | datasheet |
| light-detection factor bottom / top | 0.80 / 0.75 | tuned |

- Meshes are real foils: geometric transmission (2.45/2.6)² = 0.89 at normal incidence, less at oblique incidence.
  Total reflection at the surface beyond 36.3°.
- Maps: S1 on a 2×2×2 mm³ grid in the liquid, S2 on 1×1 mm² in (x, y) for light from the gas gap, S1 of the outer
  liquid smoothed with 2 mm. At mid-height 7.7 % of the S1 photons are detected, 81 % by the bottom PMT; 4.2 % of the
  S2 photons reach the top PMT. Photons are distributed over the channels multinomially (S1 at the site, S2 at its gate
  crossing).
- Timing: singlet/triplet 3.1/24 ns, singlet fraction 0.25 for ER (recombination time absorbed); PMT transit-time
  spread 2 ns (assumed).
- Double PE probability 0.2 (literature, not measured in XAMS; the LED gain calibration does not include it). SPE
  charge Gaussian, relative width 0.37–0.44 (top channels) and 0.51 (bottom).
- Digitiser V1725 (14 bit, 250 MS/s): measured gains and SPE pulse shape, Gaussian noise 2.3–3.7 ADC rms, baseline,
  14-bit clipping, per-channel self-trigger with the data thresholds (16–30 ADC).
- Position reconstruction with the simulation-made map: resolution 1.4 mm per coordinate at 3000 top PE, 0.7 mm at
  30 000. The simulated S2 light collection drops by about a quarter from the centre to the wall.

![Light maps](img/paper/light.png)

*(a) S1 detection probability vs height (r < 15 mm). (b) Share of top-PMT sector 1 in the S2 light vs emission
position.*

## Tuning details

- Light detection: truth photons and electrons of full-absorption ¹³⁷Cs events paired with the raw S1 and the
  lifetime-corrected S2_top, single site, r < 20 mm, drift time 7–35 µs. In one photopeak the factor is degenerate with
  the photon yield; the Doke line over many lines and fields separates them.
- S2 response: with the light detection fixed the simulated S2_top per electron is 1.51 times the data's; the EL factor
  0.661 absorbs extraction × EL yield × S2 light collection. Candidates: the NEST temperature (at 177 K the extraction is
  1.31 lower, leaving an EL factor of 0.87), the EL yield of the cold vapour, EL near the bars, the S2 light collection
  (4.2 %), the double-PE probability. The uncertainty of the shift alone changes the extraction by ±7 %.
- m₁₀ fit: fast model that redraws NEST quanta for the true sites and applies the detector response of the same events
  (seconds per evaluation). χ² with statistical errors only, not inflated. Photons/electrons of NEST at 662 keV are
  6.4 % above the data's independently of W (W conventions 13.7 vs 13.46 eV differ by 1.8 %).
- Resolution and corrections: corrected with position maps of 8 mm binning in the convention of the simulation,
  instead of the procedure of the data, the simulated photopeaks are 25–35 % broader than measured; with the
  procedure of the data the photopeak widths agree.
- The simulations of the paper were tuned to an earlier Doke line (g1 = 0.0686, g2_top = 0.264) and use m₁₀ = 0.0711 ±
  0.0009 at 97 V/cm; differences about 1 %.

## Further comparisons with data

![S2 width](img/paper/s2_width.png)

*S2 width w50 vs drift time, single sites at 5 < r < 20 mm, 100–800 keV: simulation (median, 16–84 % band), data with
and without source.*

![Drift time and r²](img/paper/distributions.png)

*Drift time (a) and r² (b) of the single-site ¹³⁷Cs events at r < 20 mm: data and simulation plus background.*

![Radius](img/paper/radius.png)

*Combined energy at all radii and at r < 20 mm.*

- Lattice for all events (not only S2 > 10⁴ PE): 0.08 and 0.07 in the data, 0.06 and 0.05 in the simulation; the
  simulation has 11 % of its events above 10⁴ PE, the data 17 %.
- Consistency selections (data only): for ¹³⁷Cs in the centre they keep 84 % of the data in the photopeak, 75 % in the
  Compton region and 39 % below 150 keV (49–70 % of all single sites of the three sources). Without them,
  data/(simulation + background) is 0.79 in the ¹³⁷Cs photopeak and 1.24 in the ⁶⁰Co Compton region. At 800 Hz only 3 %
  of the events have a second trigger within one maximum drift time, while the selections remove 16–61 %.
- Flat component above the ¹³⁷Cs line: at all operating points with ¹³⁷Cs between 25 and 150 V/cm the data at all
  radii between 750 and 1500 keV are 2.7–3.3 times the measured background.
- Below 50 keV the data exceed the simulation by about a factor two (threshold region, not used).
- Photopeak height checks (study `analysis/peak_height_check.py`): fine drift-time bins, echo test, echo rule, echo
  positions and the comparison with the hotspot population near the axis; results in `results/peak_height_*.json`.
