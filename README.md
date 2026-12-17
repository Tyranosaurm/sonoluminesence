# Sonoluminescence Design Workbench v2.0

A standalone Python calculator for preliminary acoustic and electrical design of a single-bubble sonoluminescence (SBSL) experiment. It combines ideal spherical-cavity modes, a piezo impedance model, series-inductor matching, amplifier screening limits, and an estimated center acoustic pressure.

**This is a design and sensitivity-study tool, not a prediction that an apparatus will produce SBSL.** Reaching the entered pressure comparison value does not establish bubble trapping, stability, or light emission. Defaults and example settings contain unverified assumptions.

## Changes in v2.0

- Input provenance labels (`assumed`, `measured`, `datasheet`, or `unknown`) with notes, saved in JSON and printed in the report.
- Frequency-by-frequency electrical screening, a dashed sinusoidal limit envelope, and red shading where the requested drive exceeds entered limits.
- Measured-impedance CSV import with embedded data, bank/per-piezo scope, and no extrapolation.
- A report summary of sampled limit violations and an illustrative acoustic-Q sensitivity table.
- Existing settings remain compatible; missing provenance is treated as assumed.

## Files and requirements

| File | Purpose |
| --- | --- |
| `sonoluminescence_designer.py` | Desktop GUI and command-line calculator |
| `requirements.txt` | Documents the standard-library-only runtime |
| `README.md` | Installation, usage, inputs, and model limitations |
| `synthetic_impedance_example.csv` | Synthetic import-format demonstration; not measurements of your transducer |
| `sbsl_candidate_24V_Q1000.json` | Optional, previously supplied conditional example; not a verified operating recipe |

Requires Python 3.9 or newer. No NumPy, SciPy, Matplotlib, or other pip packages are needed. The GUI requires Tkinter and a graphical display. Command-line reports, CSV exports, and self-tests do not require Tkinter.

The program does not connect to or control the oscilloscope, signal generator, amplifier, or other hardware.

## Quick start

Put the script and this README in the same directory, open a terminal there, and run:

```bash
python3 sonoluminescence_designer.py
```

On Windows, use `py` instead of `python3` if that is how Python is installed.

To check numerical functionality without opening the GUI:

```bash
python3 sonoluminescence_designer.py --self-test
python3 sonoluminescence_designer.py --report
```

Installing `requirements.txt` is optional because it contains only comments:

```bash
python3 -m pip install -r requirements.txt
```

If Tkinter is unavailable, install a Python distribution with Tcl/Tk support. On Debian/Ubuntu, the OS package is `python3-tk`. Tkinter is not installed through this requirements file. To check whether it works:

```bash
python3 -m tkinter
```

## Using the GUI

1. Enter the **inner water radius**, or use **Set volume...** to convert a completely filled spherical volume to radius.
2. Select an ideal boundary condition and radial drive target, or select **manual** and enter a measured drive frequency.
3. Enter capacitance and electrical parameters **per piezo**, plus the number of identical units wired in parallel.
4. Choose automatic series-inductor cancellation or enter a manual inductance. Enter winding resistance and any external series resistor separately.
5. Enter amplifier supply, chosen operating limits, and requested output voltage.
6. Choose an estimated or calibrated acoustic-pressure model. Treat unmeasured coupling and Q as assumptions.
7. Click **Calculate**. Inspect the report and flags before using the frequency plots.
8. Use **Save settings**, **Save report**, and **Save sweep** to export JSON, text, and CSV respectively. **Load settings** restores a JSON configuration.

The left control panel scrolls. The right-hand tabs are **Design results**, **Frequency sweep**, **Impedance comparison**, and **Model / instructions**.

The additional **Ringdown** tab estimates loaded acoustic Q from a measured decay.

The sweep holds the chosen inductor and requested amplifier output constant. Solid curves show the requested ideal response; dashed curves show the maximum sinusoidal response allowed by the entered electrical limits at each frequency. Red shading marks sampled intervals where the requested drive exceeds a limit. These curves do **not** simulate clipping or a physical protection controller. A large solid-curve peak can describe an unattainable operating point. The envelope does not include unspecified voltage, thermal, stability, or material limits. The piezo voltage rating remains explicitly unresolved when entered as zero.

For imported impedance, the sweep is clipped to the available frequency range. Drive frequency must be inside that range. The energy pressure estimate also requires the acoustic resonance inside that range. A calibrated pressure model does not need electrical conductance at the acoustic resonance.

## Command-line usage

Print a report using the defaults:

```bash
python3 sonoluminescence_designer.py --report
```

Load saved settings and write a report and frequency sweep:

```bash
python3 sonoluminescence_designer.py --config settings.json --report --csv sweep.csv > report.txt
```

Override the radius and select a manual 40 kHz drive:

```bash
python3 sonoluminescence_designer.py --radius-mm 36.28 --frequency-khz 40 --report
```

This sets the **drive frequency**; it does not automatically set the acoustic resonance to 40 kHz.

Open the GUI with a saved configuration:

```bash
python3 sonoluminescence_designer.py --config settings.json
```

| Option | Behavior |
| --- | --- |
| `--config PATH` | Read JSON settings |
| `--radius-mm VALUE` | Override inner water radius |
| `--frequency-khz VALUE` | Select manual drive and override its frequency |
| `--report` | Print the text report instead of launching the GUI |
| `--csv PATH` | Export a sweep; does not launch the GUI |
| `--self-test` | Run built-in numerical checks and exit |
| `--ringdown-csv PATH` | Preview a fit to a free-decay amplitude envelope |
| `--ringdown-frequency-hz HZ` | Supply the oscillation frequency measured during that decay, in Hz |
| `--apply-ringdown` | Use the fitted Q and natural resonance for `--report`, `--csv`, or `--save-config` |
| `--impedance-csv PATH` | Import measured impedance and select the measured model |
| `--compare-impedance MODEL` | Compare imported or embedded samples with `capacitance` or `BVD` and print the RMS complex impedance error |
| `--impedance-scope bank` | Interpret CSV as the complete bank (default); use `"per piezo"` for a single unit |
| `--measurement-notes TEXT` | Record measurement conditions with an imported dataset |
| `--save-config PATH` | Save JSON, including embedded measurements and provenance; suppresses GUI launch |
| `--help` | Show command-line help and model documentation |

CLI overrides are applied after the configuration is loaded. There is no CLI volume option; use radius or the GUI volume conversion.

## Understanding the inputs

### Vessel and frequencies

| Setting | Meaning |
| --- | --- |
| `radius_mm` | Inner radius of the ideal, completely filled water sphere; not glass outer radius |
| `sound_speed` | Water sound speed in m/s; default 1482 |
| `boundary` | `pressure-release` or `rigid` ideal acoustic boundary |
| `target` | `radial ground`, `radial first excited`, or `manual` drive selection |
| `manual_khz` | Drive frequency when target is manual |
| `acoustic_mode` | Radial pressure mode, or `follow target` |
| `acoustic_frequency_khz` | Acoustic resonance override; zero uses the ideal mode frequency |

For a manual drive, `follow target` uses the radial ground mode for the acoustic calculation. To use a measured cavity resonance, enter it in `acoustic_frequency_khz` separately.

The volume conversion assumes `V = 4*pi*R^3/3`. Entering 200 mL does not model 200 mL of water inside a partly filled 500 mL flask. Glass elasticity, neck geometry, supports, partial filling, and attached transducer mass are omitted.

### Piezo bank

| Setting | Meaning |
| --- | --- |
| `capacitance_nf` | Static capacitance C0 of one piezo, in nF |
| `parallel_count` | Positive integer number of identical parallel piezos |
| `piezo_power_w` | Entered real electrical power ceiling per piezo |
| `piezo_voltage_limit` | AC terminal limit in V RMS; zero means unknown |
| `model` | `capacitance`, `BVD`, or `measured` |
| `piezo_resistance` | Series Rp for capacitance model, or motional Rm for BVD, in ohms per unit |
| `mechanical_khz` | BVD motional series resonance in kHz |
| `mechanical_q` | BVD motional quality factor |

In measured mode, C0 and Rp/Rm do not determine the modeled impedance; C0 still supplies the separately labeled capacitance-only reference inductance. The mechanical frequency and Q affect only the BVD electrical model. They are not the acoustic cavity frequency or acoustic Q. A seller's resonance-impedance upper bound is not a measurement of Rm. Advertised watts do not determine impedance, efficiency, or permissible AC voltage. An insulation-test voltage is not an AC operating rating.

### Inductor and amplifier

| Setting | Meaning |
| --- | --- |
| `tuning` | `automatic` reactance cancellation or `manual` inductance |
| `inductance_mh` | Manual series inductance in mH |
| `coil_resistance` | Winding resistance in ohms |
| `series_resistance` | Separate external series resistor, in ohms |
| `al_nh` | Measured inductance factor in nH/turn²; zero skips turns estimate |
| `core_area_mm2` | Effective core cross-sectional area for flux estimate |
| `supply_v` | Amplifier DC supply voltage |
| `voltage_headroom` | Fraction of ideal BTL voltage swing available; 0 to 1, excluding zero |
| `current_limit_rms` | Chosen amplifier RMS output-current ceiling |
| `amp_real_power_w` | Chosen amplifier real output-power ceiling |
| `efficiency` | Assumed amplifier efficiency for supply-current estimate |
| `gain_db` | Voltage gain used to estimate required generator input |
| `source_rms` | Requested differential amplifier output voltage, V RMS |
| `desired_piezo_rms` | Separate terminal-voltage target used for inverse sizing |

**Requested source voltage and desired piezo voltage are different inputs.** The report's operating point and sweep use `source_rms`. The sizing section calculates what source would be needed to reach `desired_piezo_rms`; entering that target does not change the simulated operating point.

For a sine wave, `Vpeak = sqrt(2)*Vrms` and `Vpp = 2*sqrt(2)*Vrms`. The amplifier source voltage is measured across its output pair. Piezo voltage is across the bank, after the matching network, and can be substantially larger near electrical resonance.

The screening ceiling considers entered supply swing, amplifier current, amplifier real power, piezo power, and piezo voltage when known. It does not enforce a full hardware operating envelope. The reported minimum supply is a voltage-swing calculation, not a valid supply recommendation below the chip's operating range.

### Acoustic pressure

| Setting | Meaning |
| --- | --- |
| `pressure_model` | `energy estimate` or `calibrated` |
| `acoustic_q` | Assumed or measured loaded acoustic Q |
| `coupling_percent` | Assumed percentage of real piezo input delivered to the selected mode at resonance |
| `water_density` | Water density in kg/m³ |
| `effective_volume_ml` | Effective modal volume; zero uses the ideal radial-mode calculation |
| `sensitivity_kpa_per_v` | Measured center pressure in kPa peak per V RMS across the piezo bank at resonance |
| `pressure_target_bar` | Peak acoustic pressure comparison value; default 1.3 bar |

**If you have no pressure calibration:** select `energy estimate` and leave `sensitivity_kpa_per_v` at zero. Do not invent a measured sensitivity to make the result reach the target.

**If you have a calibration:** divide measured center peak acoustic pressure by the bank's measured RMS voltage at the same resonance. For example, 50 kPa peak at 10 V RMS gives 5 kPa peak/V RMS. This is an arithmetic example, not a calibration for your apparatus. A pickup's output voltage alone is insufficient to establish absolute pressure without a known pressure response.

In calibrated mode, the entered sensitivity replaces the energy-derived sensitivity. Coupling, density, and modal volume no longer determine pressure amplitude, but acoustic Q still determines detuning response. Recalibrate after changing the vessel, mounting, transducer bank, or other relevant conditions.

The comparison value is the acoustic pressure amplitude about the ambient pressure, not absolute pressure, RMS pressure, or peak-to-peak pressure. One bar is 100 kPa. The script uses 1.2–1.4 bar peak as a typical comparison band, not a universal onset threshold. See the reference and limitations below.

### Estimating acoustic Q from ringdown

Choose a portion of the free decay dominated by one acoustic mode, after the drive stops and before the signal reaches the noise floor. Supply the oscillation frequency measured from that same recording in Hz. The CSV contains the **amplitude envelope** in positive linear units at three or more strictly increasing times in milliseconds. Relative amplitudes such as pickup voltage work. For a signed waveform, extract peak amplitudes first. Convert dB or power readings to linear amplitude before import.

This synthetic example represents a 2 ms amplitude decay time. Save it as `decay.csv` to try the commands below.

```csv
time_ms,amplitude
0,1
1,0.606530659713
2,0.367879441171
4,0.135335283237
```

```bash
python3 sonoluminescence_designer.py --ringdown-csv decay.csv --ringdown-frequency-hz 20000
python3 sonoluminescence_designer.py --ringdown-csv decay.csv --ringdown-frequency-hz 20000 --apply-ringdown --save-config fitted.json
```

The first command previews the fit. The second saves `acoustic_q` and `acoustic_frequency_khz` with measured provenance, including the source filename and fit summary. Add `--config settings.json` to apply the fit to an existing design. In the GUI, open **Ringdown**, choose the CSV, enter the frequency, and click **Preview fit**. Choose **Apply Q and resonance** to update those two fields, then **Calculate** or **Save settings**.

The fit uses ordinary least squares on `ln(amplitude)` versus time, with equal weight for each sample. For an envelope `A(t) = A0 exp(-t/τ)`, the fitted slope is `-1/τ`. With τ in seconds and measured oscillation frequency `fd` in Hz, the natural resonance is `f0 = sqrt(fd² + (1/(2πτ))²)` and the loaded quality factor is `Q = π f0 τ`. The example gives about 20,000.158 Hz and Q = 125.665. The workbench accepts decaying fits with Q ≥ 1. The reported R² measures how closely log amplitude follows a straight line over the supplied interval. Multiple modes and the noise floor can bias the fitted decay time.

### Sweep and generator

`sweep_min_khz` and `sweep_max_khz` set the plotted/exported frequency range. `generator_max_khz` is used to flag a selected target beyond the entered generator capability; it does not truncate the sweep. The default generator ceiling is 50 kHz.

## Settings files

Settings use a JSON object with the scalar names above plus nested `provenance` and embedded `impedance_data` fields. Missing fields use the defaults in `Settings`; unknown fields are rejected. JSON requires double quotes and does not support comments.

A minimal configuration for a low-amplitude exploratory calculation is:

```json
{
  "radius_mm": 36.28,
  "target": "manual",
  "manual_khz": 40.0,
  "capacitance_nf": 8.5,
  "parallel_count": 1,
  "model": "capacitance",
  "tuning": "automatic",
  "source_rms": 1.0,
  "pressure_model": "energy estimate"
}
```

Unspecified resistance, acoustic Q, coupling, and other values remain illustrative defaults. This example intentionally does not assert that the cavity resonance is 40 kHz.

The optional `sbsl_candidate_24V_Q1000.json` assumes acoustic Q = 1000 and a 24 V supply. A higher Q in a settings file does not improve the physical vessel. That scenario must be supported by measurements before its pressure estimate is used for design decisions.

## Input provenance

Use **Input provenance** in the GUI to choose an input, select its status, enter a note, and click **Save label / note**. Use **Save settings** to retain the changes. Click **Calculate** to refresh the report.

All unlabeled values are treated as assumptions. Labels record your evidence; they are not independent verification. Review labels after editing values or changing hardware. In particular, a `measured` label should describe the value actually entered, with its measurement conditions. A zero piezo voltage limit is reported as unknown regardless of its label.

Example JSON metadata:

```json
{
  "acoustic_q": 100,
  "provenance": {
    "acoustic_q": {
      "status": "assumed",
      "note": "Illustrative value pending a loaded-vessel measurement"
    }
  }
}
```

The Q sensitivity table varies Q by factors of 0.1, 1, and 10 (minimum Q of 1) at fixed terminal voltage and coupling. It recalculates detuning. These are hypothetical scenarios, not measured uncertainty bounds or recommended hardware settings.

## Importing measured impedance

Use **Import impedance** in the GUI. Select a CSV, enter `bank` or `per piezo`, and record mounting, water fill, temperature, drive level, and any fixture correction. Set the drive and acoustic frequencies appropriately and click **Calculate**. The program does not acquire measurements or de-embed the fixture for you.

The accepted CSV headers are exactly one of these formats:

```csv
f_hz,r_ohm,x_ohm
30000,20,-100
40000,25,-80
50000,30,-60
```

or:

```csv
f_hz,z_ohm,phase_deg
30000,100,-60
40000,80,-45
50000,60,-30
```

These rows illustrate the formats only. They are not measured transducer values. Use Hz, ohms, and degrees; capacitive reactance and impedance phase are negative. Polar phase is **voltage relative to current**, not an arbitrary oscilloscope channel phase difference. Convert your measurement arrangement to complex impedance first.

The importer sorts rows by frequency, rejects duplicates, nonfinite values, negative resistance, zero impedance, and datasets with fewer than two points. Polar inputs need positive magnitude and phase within −90 to +90 degrees. It linearly interpolates real and imaginary impedance, not magnitude and phase. Use dense sampling around resonances; interpolation cannot recover features you did not measure.

For `bank`, values already describe all parallel units. Changing the count after import is rejected until you restore the count or import new bank data. For `per piezo`, the imported impedance is divided by the entered count, assuming identical parallel units. That assumption does not model interactions between differently mounted transducers.

Saved settings embed `impedance_data` as rows of `[f_hz, r_ohm, x_ohm]`, plus `impedance_scope`, `impedance_bank_count`, `impedance_filename`, and `impedance_notes`. The original CSV is not needed when reopening those settings. Changing mounting or fill can invalidate measurements even when the count is unchanged.

Try the supplied **synthetic** example from a directory containing the script and CSV:

```bash
python3 sonoluminescence_designer.py --impedance-csv synthetic_impedance_example.csv --impedance-scope bank --measurement-notes "SYNTHETIC demonstration, not bench data" --frequency-khz 40 --save-config imported_example.json --report --csv imported_sweep.csv
```

That example spans 10–60 kHz and represents an artificial 8.5 nF capacitor with 20 ohms series resistance. Its acoustic resonance remains the ideal default cavity mode. Do not interpret its pressure output as calibration of your apparatus.

### Comparing a model with measured impedance

Import the impedance CSV or load settings containing embedded samples. Open **Impedance comparison**, select **capacitance** or **BVD** under **Comparison model**, and click **Compare**. The two plots show the bank's resistance and reactance in ohms. Dots mark imported samples. The line connects model values evaluated at those same frequencies. To try another set of model parameters, edit the per-piezo inputs and click **Compare** again.

For a command-line comparison using the default capacitance model parameters, run

```bash
python3 sonoluminescence_designer.py --impedance-csv synthetic_impedance_example.csv --compare-impedance capacitance
```

The bundled example gives 101 samples and an RMS complex impedance error of about `1.15e-9` ohms, reflecting rounding in the synthetic CSV. With `capacitance_nf` set to 9, the error rises to about 42.91 ohms. To compare against parameters and measurements embedded in a saved configuration, use `--config settings.json --compare-impedance BVD`.

The error is `sqrt(mean((R_model - R_measured)^2 + (X_model - X_measured)^2))`, with equal weight for each original sample. Both impedances describe the whole bank. Per-piezo measurements are divided by the parallel count once. The comparison uses the full measurement range independently of the sweep bounds, drive frequency, and acoustic resonance. It evaluates the parameters you entered. The **Impedance model** setting still selects the model for the design report and frequency sweep.

## Calculation summary

- **Modes:** `f = c*x/(2*pi*R)`. Pressure-release roots satisfy `j_l(x)=0`; rigid roots satisfy `j_l'(x)=0`. The report includes two radial modes and selected angular modes. “Radial first excited” is not necessarily the second-lowest mode overall; the rigid static zero mode is omitted.
- **Capacitance model:** each piezo has `Z = Rp + 1/(j*omega*C0)`.
- **BVD model:** C0 is in parallel with a series Rm–Lm–Cm branch, where `Lm = Qm*Rm/omega_r` and `Cm = 1/(omega_r*Qm*Rm)`.
- **Measured model:** interpolate imported real and imaginary impedance within the data range, respecting bank/per-piezo scope. No extrapolation is performed.
- **Parallel bank:** single-unit impedance is divided by the number of identical units.
- **Matching:** automatic `L = max(0, -Im(Zbank)/omega)` at the chosen drive frequency. The separate capacitance-only estimate is `L = 1/(omega^2*Ctotal)`.
- **Operating point:** source drives the bank through coil resistance, external series resistance, and the series inductor. Real electrical power is computed from the real part of impedance.
- **BTL voltage ceiling:** `Vsource,max = Vsupply*voltage_headroom/sqrt(2)` before other entered limits are considered.
- **Turns estimate:** `N = ceil(sqrt(L/AL))` after unit conversion. Remeasure the actual winding; rounding changes inductance.

For the pressure estimate, the radial mode shape is normalized to unit center pressure. Its effective volume is:

```text
Veff = 4*pi*R^3/x^2 * (1/2 - sin(2*x)/(4*x))
```

The resonant energy model gives:

```text
p_peak,res = sqrt(2*rho*c^2*Qa*eta*Pe_ref / (omega0*Veff))
Pe_ref = Vpiezo_rms(f)^2 * Re[1/Zbank(f0)]
```

Here `eta = coupling_percent/100`. Away from resonance, the script multiplies a resonant pressure-per-voltage sensitivity by the terminal voltage and a single-oscillator response:

```text
D(f) = (1/Qa) / sqrt((1-(f/f0)^2)^2 + ((f/f0)/Qa)^2)
p_peak(f) = Vpiezo_rms(f) * Sres * D(f)
```

`Pe_ref` is equivalent resonant electrical power at the same terminal voltage, not actual off-resonance acoustic input. This is a local, linear approximation near an isolated mode, not a self-consistent broadband electromechanical model.

## Outputs and interpretation

The report separates the requested operating point, inverse voltage sizing, electrical screening ceiling, acoustic-pressure estimate, and assumptions/flags.

The CSV contains frequency, RMS current, RMS piezo voltage, real piezo and source power, coil and resistor losses, inductor RMS voltage, total impedance magnitude and phase, peak/RMS center pressure, peak pressure in bar, acoustic response, and pressure-to-target ratio. Frequency is in Hz; impedance is in ohms; phase is in degrees. The exported frequency grid includes additional points near selected resonances and all imported impedance frequencies within the sweep. It is not necessarily uniformly spaced.

New CSV columns are:

| Column | Meaning |
| --- | --- |
| `max_source_rms` | Largest sinusoidal amplifier output allowed by entered electrical limits at that frequency |
| `limiting_constraint` | Constraint setting that ceiling |
| `exceeded_limits` | Semicolon-separated limits exceeded by the requested source |
| `within_entered_limits` | Whether the requested source meets those entered limits |
| `piezo_voltage_rating_known` | Whether a positive piezo voltage rating was entered |
| `within_generator_range` | Whether frequency is within the entered generator ceiling |
| `envelope_piezo_rms` | Piezo RMS voltage at the electrical ceiling |
| `envelope_current_rms` | Series RMS current at that ceiling |
| `envelope_piezo_power_w` | Real bank power at that ceiling |
| `envelope_center_peak_kpa` | Conditional pressure estimate at that ceiling |

A `True` electrical-limit flag does not mean the piezo voltage rating is known, the generator supports the frequency, or SBSL is feasible. Check those columns and the report separately. Sampling can still miss narrow peaks between data points.

Use the report to distinguish:

1. **Electrical feasibility under entered limits.** Can the modeled source deliver the requested operating point?
2. **Conditional acoustic estimate.** What pressure follows from the entered Q, coupling, or calibration?
3. **Experimental SBSL.** This requires evidence of a trapped, stable, light-emitting bubble; the script does not calculate or verify it.

## Limitations and bench use

- The two ideal cavity boundary conditions are comparisons, not guaranteed bounds on a glass flask's resonance.
- Electrical matching does not change the transducer's mechanical resonance or establish the required cavity mode.
- Acoustic pressure depends strongly on assumed Q and coupling. At resonance the estimate scales as voltage times `sqrt(Qa*eta)`.
- An independently entered acoustic response can double-count a resonance already represented in a fitted loaded BVD model. Avoid treating these as independent gains without checking the model interpretation.
- No bubble dynamics, gas diffusion, shape stability, light-emission model, or cavitation-dependent loading is included.
- No Class-D switching, board output filter, clipping waveform, protection behavior, feedback stability, or thermal transient model is included.
- The coil model omits core loss, saturation enforcement, winding capacitance, and self-resonance. A calculated turn count or flux estimate is not a component qualification.
- Unknown piezo voltage limits are omitted from the numerical ceiling and flagged; they are not assumed unlimited in the hardware.
- The program imports impedance but does not fit BVD parameters, de-embed fixtures, or automatically acquire measurements. Those remain future improvements.

Begin hardware characterization at low drive and measure the mounted, filled assembly. Verify actual component voltage, current, thermal, and frequency limits before increasing amplitude. Treat BTL outputs as floating: neither output terminal is ground. Do not attach a grounded scope clip to a BTL output or parallel independent stereo outputs. Use measurement arrangements appropriate to the differential voltage and instrument grounding. Keep resonant power wiring off solderless breadboards.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| GUI fails to start | Tkinter installation and graphical display; try `--report` |
| Editing manual frequency changes nothing | Set drive target to `manual` |
| Manual L has no effect | Set inductor selection to `manual` |
| Changing mechanical Q has no electrical effect | Select `BVD`; capacitance mode does not use motional parameters |
| Changing coupling has no pressure effect | Calibrated mode replaces the energy-derived sensitivity |
| Pressure is very small at a manual drive frequency | Check the separate acoustic resonance and acoustic Q |
| Automatic inductance is zero | Modeled impedance is resistive or inductive; positive series L cannot cancel it |
| Requested source exceeds limits | Displayed calculations still assume an unclipped ideal source; reduce drive or revise verified hardware constraints |
| Measured model rejects a frequency | Set the selected drive within CSV coverage; for energy estimates the acoustic resonance must also be covered |
| Piezo count change is rejected | A bank measurement is tied to its recorded count; restore it or import new data |
| JSON fails to load | Check exact setting names, double quotes, valid numeric values, and absence of comments |

The self-test checks mathematical relationships, both CSV formats, interpolation and measurement scope, invalid-data rejection, JSON round trips, and frequency-dependent electrical limits. It does not validate your hardware or demonstrate SBSL.

## Reference and further documentation

The script's module docstring, also shown in the GUI's **Model / instructions** tab, contains detailed assumptions and verification references. The SBSL comparison discussion cites Brenner, Hilgenfeldt, and Lohse (2002), *Single-bubble sonoluminescence*, *Reviews of Modern Physics* **74**, 425, DOI `10.1103/RevModPhys.74.425`.

This README documents v2.0. Input provenance, measured-impedance import, and sweep-wide limit screening are implemented. Automatic impedance fitting, a coupled electromechanical model, a board output-filter model, and hardware control are not included.
