#!/usr/bin/env python3
"""SBSL preliminary design workbench v2.0, Python 3.9+, standard library only.
NEW: Import impedance CSV with f_hz,r_ohm,x_ohm or f_hz,z_ohm,phase_deg.
Specify bank or per piezo scope; values are embedded in saved JSON. No extrapolation.
Input provenance stores assumed/measured/datasheet/unknown labels and notes.
Sweep compares requested source with a frequency-dependent sinusoidal limit
 envelope (not simulated clipping). Unknown piezo voltage ratings remain unverified.
Run: python3 sonoluminescence_designer.py
CLI: python3 sonoluminescence_designer.py --report
     python3 sonoluminescence_designer.py --radius-mm 36.28 --frequency-khz 40 --report
     python3 sonoluminescence_designer.py --config settings.json --report --csv sweep.csv
     python3 sonoluminescence_designer.py --impedance-csv synthetic_impedance_example.csv --compare-impedance capacitance
     python3 sonoluminescence_designer.py --self-test
GUI needs Tkinter (included with python.org macOS/Windows installers; on Debian
install python3-tk). No NumPy, SciPy, matplotlib, network, or hardware access.

MODEL NOTES
The volume is a completely filled spherical water cavity, not a partially filled
flask. R is INNER WATER radius. f=c*x/(2*pi*R). Pressure-release: j_l(x)=0.
Rigid: j_l'(x)=0. A static rigid zero mode is omitted. 'Radial ground/excited'
means the first two NONZERO l=0 modes, not the two lowest modes of all l.
Glass elasticity, neck, supports and piezo loading are omitted. These two boundary
choices are comparisons, NOT guaranteed bounds for a real glass-shell system.
Use measured frequency override for actual design. Acoustic pressure is a
single-mode LINEAR estimate with user-supplied coupling/Q or calibration.
Bubble stability and light emission are not predicted.

CENTER-PRESSURE MODEL (peak acoustic amplitude, not absolute pressure)
Select one radial mode with shape phi(r)=j0(x*r/R), normalized phi(0)=1.
Veff=integral(phi^2 dV)=4*pi*R^3/x^2*(1/2-sin(2*x)/(4*x)).
At resonance E=p_peak^2*Veff/(2*rho*c^2) and Pmode=omega0*E/Qa.
Thus p_peak,res=sqrt(2*rho*c^2*Qa*eta*Pe_ref/(omega0*Veff)).
eta is the assumed fraction of REAL piezo electrical input delivered to this
selected mode AT RESONANCE. It includes mounting, geometry, phasing and losses.
Default eta=1% and Qa=100 are illustrative, NOT measurements of your apparatus.
Pe_ref=Vp_rms(f)^2 * Re[1/Zpiezo(f0)]: equivalent resonant input at the same
terminal voltage. This defines a resonant pressure-per-voltage sensitivity.
We extrapolate with a voltage-driven single-oscillator response:
D(f)=(1/Qa)/sqrt((1-(f/f0)^2)^2+((f/f0)/Qa)^2); D(f0)=1.
p_peak(f)=Vp_rms(f)*Sres*D(f). Constant force/voltage coupling is an approximation
near ONE isolated mode, not a self-consistent broadband electromechanical model.
Do not interpret eta*Pe(f) as actual acoustic power off resonance or multiply
this Q gain onto a BVD model already fitted to the same loaded cavity resonance.
Alternative: enter measured Sres in kPa peak per V RMS across the piezo BANK at
f0. Calibration supersedes eta, density and Veff in pressure prediction; Qa still
sets detuning. Recalibrate after changing mounting, piezo count or vessel.
A measured f0 override retains the ideal Veff unless a measured Veff is entered.

Benchmark: Brenner, Hilgenfeldt & Lohse (2002), Rev. Mod. Phys. 74, 425,
p.435: typical center forcing pressure ~1.2-1.4 bar (PEAK), not a universal onset
threshold. Default comparison target=1.3 bar. Bubble size, gas, temperature,
frequency and shape/diffusive stability matter. This is not a Rayleigh-Plesset
or Gilmore threshold calculation. Near cavitation, Q/coupling become nonlinear;
large predicted pressures are linear extrapolations, not achievable guarantees.
At the exact center of an ideal radial mode, particle velocity is zero by
symmetry despite finite pressure. Do not infer center displacement from p/rho/c.
Reference: https://doi.org/10.1103/RevModPhys.74.425

Electrical model: source -> coil + external series resistance -> parallel bank
of identical piezos. One channel only. Capacitance model uses Rp + 1/(jwC0).
Optional Butterworth-Van Dyke (BVD) model uses C0 in parallel with series Rm,Lm,Cm.
Rm, Qm, fr are independent user inputs, NOT inferred from advertised wattage or
'<=20 ohm' impedance. In BVD, Lm=Qm*Rm/wr and Cm=1/(wr*Qm*Rm).
Coil resistance and an external resistor are separate. Core loss is not modeled.
Measured mode linearly interpolates real/imaginary CSV impedance; no extrapolation.
Automatic L cancels measured/model piezo reactance ONLY when it is capacitive.
Source is an ideal sinusoidal BTL voltage source with user-entered operating
limits. Class-D switching, LC output filters, protection, feedback stability,
back-powering, harmonics and heating transients are NOT modeled.
Power is real electrical input, not acoustic power. Limits are screening checks,
not a certification. Unknown piezo AC voltage limit is represented by zero.
Do not interpret an insulation-test voltage as a drive voltage rating.

Sources / verification references (accessed 2026-11-01):
https://link.springer.com/chapter/10.1007/978-3-030-44787-8_13
https://www.piceramic.com/en/expertise/piezo-technology/fundamentals
https://www.ti.com/lit/ds/symlink/tpa3116d2.pdf
https://www.ti.com/lit/an/slaa701a/slaa701a.pdf
Your Chiffonade listing supplies C0=8.5 nF, fr=40 kHz, advertised 35 W.
Default Rm/Rp=20 ohm and Qm=50 are EXAMPLES, not verified specifications.
"""
import argparse
import cmath
import csv
import json
import math
from dataclasses import dataclass, asdict, replace, field
from pathlib import Path

@dataclass
class Settings:
    radius_mm: float = (3*200000/(4*math.pi))**(1/3)
    sound_speed: float = 1482.0
    boundary: str = 'pressure-release'
    target: str = 'radial ground'
    manual_khz: float = 40.0
    capacitance_nf: float = 8.5
    parallel_count: int = 1
    piezo_power_w: float = 35.0
    piezo_voltage_limit: float = 0.0
    model: str = 'capacitance'
    piezo_resistance: float = 20.0
    mechanical_khz: float = 40.0
    mechanical_q: float = 50.0
    tuning: str = 'automatic'
    inductance_mh: float = 1.86252
    coil_resistance: float = 1.0
    series_resistance: float = 22.0
    al_nh: float = 0.0
    core_area_mm2: float = 370.0
    supply_v: float = 12.0
    voltage_headroom: float = 0.85
    current_limit_rms: float = 0.5
    amp_real_power_w: float = 10.0
    efficiency: float = 0.85
    gain_db: float = 20.0
    source_rms: float = 1.0
    desired_piezo_rms: float = 5.0
    generator_max_khz: float = 50.0
    sweep_min_khz: float = 10.0
    sweep_max_khz: float = 60.0
    acoustic_mode: str = 'follow target'
    acoustic_frequency_khz: float = 0.0
    acoustic_q: float = 100.0
    coupling_percent: float = 1.0
    water_density: float = 998.0
    effective_volume_ml: float = 0.0
    pressure_model: str = 'energy estimate'
    sensitivity_kpa_per_v: float = 0.0
    pressure_target_bar: float = 1.3
    # Embedded data make exported settings portable; no external CSV is needed.
    impedance_data: list = field(default_factory=list)
    impedance_scope: str = 'bank'
    impedance_bank_count: int = 1
    impedance_filename: str = ''
    impedance_notes: str = ''
    provenance: dict = field(default_factory=dict)

VERSION = '2.0'
COMPARISON_MODELS = ('capacitance', 'BVD')
PROVENANCE_STATES = ['assumed', 'measured', 'datasheet', 'unknown']
PROVENANCE_EXCLUDED = {'impedance_data', 'impedance_scope', 'impedance_bank_count',
    'impedance_filename', 'impedance_notes', 'provenance'}

def origin(s, key):
    item = s.provenance.get(key, {})
    return item.get('status', 'assumed')

@dataclass(frozen=True)
class RingdownFit:
    sample_count: int
    tau_ms: float
    r_squared: float
    frequency_hz: float
    natural_hz: float
    acoustic_q: float


def fit_ringdown(path, frequency_hz):
    """Fit the log of a single-mode amplitude envelope against time."""
    if not math.isfinite(frequency_hz) or frequency_hz <= 0:
        raise ValueError('Ringdown oscillation frequency must be positive and finite (Hz)')
    times, log_amplitudes = [], []
    with open(path, newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream, strict=True)
        try:
            headers = reader.fieldnames or []
            if sorted(headers) != ['amplitude', 'time_ms']:
                raise ValueError('Ringdown CSV needs two columns named time_ms and amplitude')
            for row in reader:
                try:
                    if None in row:
                        raise ValueError('too many columns')
                    time_ms = float(row['time_ms'])
                    amplitude = float(row['amplitude'])
                    if not math.isfinite(time_ms) or (times and time_ms <= times[-1]):
                        raise ValueError('times must be finite and strictly increasing')
                    if not math.isfinite(amplitude) or amplitude <= 0:
                        raise ValueError('amplitudes must be positive and finite')
                except (TypeError, ValueError) as error:
                    raise ValueError(f'Ringdown CSV line {reader.line_num}: {error}') from error
                times.append(time_ms)
                log_amplitudes.append(math.log(amplitude))
        except csv.Error as error:
            raise ValueError(f'Ringdown CSV line {reader.line_num}: {error}') from error

    count = len(times)
    if count < 3:
        raise ValueError('Ringdown fit requires at least three amplitude samples')
    # Scale time to [0, 1] before centering so the fit is independent of the time origin.
    span_ms = times[-1] - times[0]
    if not math.isfinite(span_ms):
        raise ValueError('Ringdown time span exceeds the supported numeric range')
    x = [(t - times[0]) / span_ms for t in times]
    mean_x = math.fsum(x) / count
    mean_y = math.fsum(log_amplitudes) / count
    centered_x = [value - mean_x for value in x]
    centered_y = [value - mean_y for value in log_amplitudes]
    slope = (math.fsum(dx * dy for dx, dy in zip(centered_x, centered_y))
             / math.fsum(dx * dx for dx in centered_x))
    if slope >= 0 or min(log_amplitudes) == max(log_amplitudes):
        raise ValueError('Ringdown fit requires a decaying amplitude envelope')
    tau_ms = -span_ms / slope
    if not math.isfinite(tau_ms) or tau_ms <= 0:
        raise ValueError('Fitted decay time exceeds the supported numeric range')
    residual_ss = math.fsum((dy - slope * dx)**2 for dx, dy in zip(centered_x, centered_y))
    total_ss = math.fsum(dy * dy for dy in centered_y)
    r_squared = max(0.0, 1 - residual_ss / total_ss)
    # For an amplitude envelope exp(-t/tau), omega_0^2 = omega_d^2 + 1/tau^2.
    natural_hz = math.hypot(frequency_hz, (1000 / (2 * math.pi)) / tau_ms)
    acoustic_q = math.hypot(math.pi * (frequency_hz * (tau_ms / 1000)), 0.5)
    if not math.isfinite(natural_hz) or not math.isfinite(acoustic_q):
        raise ValueError('Fitted resonance or Q exceeds the supported numeric range')
    if acoustic_q < 1:
        raise ValueError('Fitted acoustic Q is below the workbench model minimum of 1')
    return RingdownFit(count, tau_ms, r_squared, frequency_hz, natural_hz, acoustic_q)


def ringdown_summary(fit):
    return (f'Ringdown fit ({fit.sample_count} amplitude samples)\n'
            f'Measured oscillation frequency: {fit.frequency_hz:.10g} Hz\n'
            f'Amplitude decay time: {fit.tau_ms:.8g} ms\n'
            f'Log-amplitude R²: {fit.r_squared:.6g}\n'
            f'Natural resonance: {fit.natural_hz:.10g} Hz\n'
            f'Loaded acoustic Q: {fit.acoustic_q:.8g}')


def apply_ringdown(s, fit, path):
    note = (f'Derived from ringdown envelope {Path(path).name}, {fit.sample_count} samples, '
            f'oscillation {fit.frequency_hz:.10g} Hz, amplitude decay time {fit.tau_ms:.8g} ms, '
            f'log-amplitude R² {fit.r_squared:.6g}.')
    provenance = dict(s.provenance)
    for key in ('acoustic_q', 'acoustic_frequency_khz'):
        provenance[key] = {'status': 'measured', 'note': note}
    return replace(s, acoustic_q=fit.acoustic_q, acoustic_frequency_khz=fit.natural_hz / 1000,
                   provenance=provenance)


def import_impedance(s, path, scope='bank', notes=''):
    """Import passive small-signal Z; all frequencies are Hz and impedances ohms.

    Exactly one representation: f_hz,r_ohm,x_ohm OR
    f_hz,z_ohm,phase_deg. Data describe a bank or one piezo.
    """
    if scope not in ['bank', 'per piezo']:
        raise ValueError('Impedance scope must be bank or per piezo')
    rows = []
    with open(path, newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        headers = set(reader.fieldnames or [])
        rectangular = {'f_hz', 'r_ohm', 'x_ohm'} <= headers
        polar = {'f_hz', 'z_ohm', 'phase_deg'} <= headers
        if rectangular == polar:
            raise ValueError('CSV needs exactly one representation: f_hz,r_ohm,x_ohm OR f_hz,z_ohm,phase_deg')
        for line, row in enumerate(reader, 2):
            try:
                f = float(row['f_hz'])
                if rectangular:
                    r, x = float(row['r_ohm']), float(row['x_ohm'])
                else:
                    mag, phase = float(row['z_ohm']), float(row['phase_deg'])
                    if mag <= 0 or not -90 <= phase <= 90:
                        raise ValueError('Passive polar data need positive magnitude and phase in [-90,90] degrees')
                    z = cmath.rect(mag, math.radians(phase))
                    r, x = z.real, z.imag
                rows.append([f, r, x])
            except (ValueError, TypeError, KeyError) as e:
                raise ValueError(f'CSV line {line}: {e}') from e
    rows.sort(key=lambda row: row[0])
    candidate = replace(s, model='measured', impedance_data=rows,
        impedance_scope=scope, impedance_bank_count=int(s.parallel_count),
        impedance_filename=Path(path).name, impedance_notes=notes)
    validate(candidate)
    return candidate

def measured_z(s, f):
    rows = s.impedance_data
    if not rows or not rows[0][0] <= f <= rows[-1][0]:
        raise ValueError(f'{f/1000:.6g} kHz is outside measured impedance coverage; extrapolation is disabled')
    # Find the first frequency >= f directly in the sorted measurement rows.
    lo, hi = 0, len(rows) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if rows[mid][0] < f:
            lo = mid + 1
        else:
            hi = mid
    b = rows[lo]
    if b[0] == f:
        z = complex(b[1], b[2])
    else:
        a = rows[lo - 1]
        t = (f-a[0])/(b[0]-a[0])
        z = complex(a[1]+t*(b[1]-a[1]), a[2]+t*(b[2]-a[2]))
    if abs(z)<1e-12: raise ValueError('Interpolated impedance is zero; refine measurements near this frequency')
    return z/s.parallel_count if s.impedance_scope == 'per piezo' else z


# First radial and lowest angular roots; degeneracy in m is not counted twice.
ROOTS = {
 'pressure-release': [('radial ground',0,math.pi),('radial first excited',0,2*math.pi),
                      ('dipole first',1,4.4934094579),('quadrupole first',2,5.7634591969)],
 'rigid': [('radial ground',0,4.4934094579),('radial first excited',0,7.7252518369),
           ('dipole first',1,2.0815759778),('quadrupole first',2,3.3420936574)]}

def validate(s):
    for name, val in asdict(s).items():
        if isinstance(val, (int,float)) and not math.isfinite(val):
            raise ValueError(name+' must be finite')
    positive = ['radius_mm','sound_speed','manual_khz','capacitance_nf','parallel_count',
      'piezo_power_w','piezo_resistance','mechanical_khz','mechanical_q','core_area_mm2',
      'supply_v','current_limit_rms','amp_real_power_w','desired_piezo_rms',
      'generator_max_khz','sweep_min_khz','sweep_max_khz','water_density','pressure_target_bar','acoustic_q']
    for k in positive:
        if getattr(s,k)<=0: raise ValueError(k+' must be positive')
    for k in ['piezo_voltage_limit','inductance_mh','coil_resistance','series_resistance','al_nh','source_rms','acoustic_frequency_khz','effective_volume_ml','sensitivity_kpa_per_v']:
        if getattr(s,k)<0: raise ValueError(k+' must be nonnegative')
    if not 0<=s.coupling_percent<=100: raise ValueError('Coupling percentage must be in [0,100]')
    if s.acoustic_q<1: raise ValueError('Acoustic Q must be >=1 for this modal approximation')
    if s.pressure_model=='calibrated' and s.sensitivity_kpa_per_v<=0: raise ValueError('Calibrated mode requires a positive measured sensitivity')
    if int(s.parallel_count)!=s.parallel_count: raise ValueError('parallel_count must be an integer')
    if not 0<s.efficiency<=1 or not 0<s.voltage_headroom<=1:
        raise ValueError('Efficiency and voltage headroom must be in (0,1]')
    if not -100<=s.gain_db<=100: raise ValueError('Gain must be between -100 and 100 dB')
    if s.sweep_max_khz<=s.sweep_min_khz: raise ValueError('Sweep maximum must exceed minimum')
    for k, choices in [('boundary',ROOTS),('target',['radial ground','radial first excited','manual']),
                        ('model',['capacitance','BVD','measured']),('tuning',['automatic','manual']),
                        ('acoustic_mode',['follow target','radial ground','radial first excited']),
                        ('pressure_model',['energy estimate','calibrated'])]:
        if getattr(s,k) not in choices: raise ValueError('Invalid '+k)

    if not isinstance(s.provenance, dict): raise ValueError('provenance must be an object')
    for key, item in s.provenance.items():
        if key not in Settings.__dataclass_fields__ or key in PROVENANCE_EXCLUDED:
            raise ValueError('Unknown provenance field: '+key)
        if not isinstance(item, dict) or item.get('status') not in PROVENANCE_STATES or not isinstance(item.get('note', ''), str):
            raise ValueError('Invalid provenance for '+key)
    if not isinstance(s.impedance_notes, str): raise ValueError('Impedance notes must be text')
    if s.model == 'measured':
        if s.impedance_scope not in ['bank', 'per piezo']:
            raise ValueError('Invalid impedance scope')
        if s.impedance_scope == 'bank' and s.impedance_bank_count != s.parallel_count:
            raise ValueError('Piezo count changed since bank measurement. Restore the measured count or import new bank data.')
        if not isinstance(s.impedance_data, list) or len(s.impedance_data) < 2:
            raise ValueError('Measured model needs at least two CSV data points; use Import impedance')
        previous = 0
        for row in s.impedance_data:
            if not isinstance(row, (list, tuple)) or len(row) != 3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in row):
                raise ValueError('Each impedance row must contain finite [f_hz,r_ohm,x_ohm] values')
            f, r, x = row
            if f <= previous or r < 0 or abs(complex(r,x)) == 0:
                raise ValueError('Impedance frequencies must be positive and unique, resistance nonnegative, and impedance nonzero')
            previous = f

def modes(s):
    scale=s.sound_speed/(2*math.pi*s.radius_mm*1e-3)
    return [(name,l,x*scale) for name,l,x in ROOTS[s.boundary]]

def frequency(s):
    return s.manual_khz*1000 if s.target=='manual' else dict((a,c) for a,b,c in modes(s))[s.target]

def piezo_z(s,f):
    if s.model == 'measured': return measured_z(s, f)
    w=2*math.pi*f
    c=s.capacitance_nf*1e-9
    if s.model=='capacitance': z=s.piezo_resistance+1/(1j*w*c)
    else:
        wr=2*math.pi*s.mechanical_khz*1000
        lm=s.mechanical_q*s.piezo_resistance/wr
        cm=1/(wr*s.mechanical_q*s.piezo_resistance)
        zm=s.piezo_resistance+1j*w*lm+1/(1j*w*cm)
        z=1/(1j*w*c+1/zm)
    return z/s.parallel_count

def compare_impedance(s, model):
    """Return (Hz, measured bank Z, modeled bank Z) rows and RMS complex error in ohms."""
    if model not in COMPARISON_MODELS:
        raise ValueError('Comparison model must be capacitance or BVD')
    # Embedded measurements can be present even when the active model is analytical.
    validate(replace(s, model='measured'))
    reference = replace(s, model=model)
    divisor = s.parallel_count if s.impedance_scope == 'per piezo' else 1
    rows = []
    for frequency_hz, resistance, reactance in s.impedance_data:
        measured = complex(resistance, reactance) / divisor
        rows.append((frequency_hz, measured, piezo_z(reference, frequency_hz)))
    errors = (abs(measured - modeled) for _, measured, modeled in rows)
    rms_error = math.hypot(*errors) / math.sqrt(len(rows))
    return rows, rms_error

def chosen_l(s,f):
    return max(0,-piezo_z(s,f).imag/(2*math.pi*f)) if s.tuning=='automatic' else s.inductance_mh*1e-3

def acoustic_parameters(s):
    mode=s.acoustic_mode
    if mode=='follow target':
        mode=s.target if s.target!='manual' else 'radial ground'
    x=next(x for name,l,x in ROOTS[s.boundary] if name==mode)
    R=s.radius_mm*1e-3
    f0=s.acoustic_frequency_khz*1000 if s.acoustic_frequency_khz>0 else s.sound_speed*x/(2*math.pi*R)
    veff=4*math.pi*R**3/x**2*(0.5-math.sin(2*x)/(4*x))
    if s.effective_volume_ml>0: veff=s.effective_volume_ml*1e-6
    conductance=(1/piezo_z(s,f0)).real if s.pressure_model != 'calibrated' else 0.0
    if s.pressure_model=='calibrated': sensitivity=s.sensitivity_kpa_per_v*1000
    else:
        sensitivity=math.sqrt(2*s.water_density*s.sound_speed**2*s.acoustic_q*
            s.coupling_percent/100*conductance/(2*math.pi*f0*veff))
    return dict(mode=mode,f0=f0,veff=veff,sensitivity=sensitivity,conductance=conductance)

def acoustic_point(s,f,vp):
    a=acoustic_parameters(s); ratio=f/a['f0']
    response=(1/s.acoustic_q)/math.sqrt((1-ratio**2)**2+(ratio/s.acoustic_q)**2)
    pressure=vp*a['sensitivity']*response
    return dict(center_peak_pa=pressure,center_peak_kpa=pressure/1000,
        center_rms_pa=pressure/math.sqrt(2),center_peak_bar=pressure/1e5,
        acoustic_response=response,pressure_target_ratio=pressure/(s.pressure_target_bar*1e5))

def point(s,f,L,v):
    zp=piezo_z(s,f)
    zt=zp+s.coil_resistance+s.series_resistance+1j*2*math.pi*f*L
    if abs(zt)<1e-12: raise ValueError('Zero total impedance: specify physical losses')
    i=v/abs(zt)
    result=dict(f_hz=f, current_rms=i, piezo_rms=i*abs(zp),
      piezo_power_w=i*i*zp.real, source_power_w=i*i*zt.real,
      coil_copper_w=i*i*s.coil_resistance, resistor_w=i*i*s.series_resistance,
      inductor_rms=i*2*math.pi*f*L, total_impedance=abs(zt),
      phase_deg=math.degrees(cmath.phase(zt)), piezo_z=zp)
    result.update(acoustic_point(s,f,result['piezo_rms']))
    return result

def electrical_limits(s, f, L):
    """Maximum sinusoidal source amplitude, not a clipping simulation."""
    zp = piezo_z(s, f)
    zt = zp+s.coil_resistance+s.series_resistance+1j*2*math.pi*f*L
    if abs(zt) < 1e-12:
        raise ValueError('Zero total impedance: supply a measured loss or series resistance')
    i = 1/abs(zt)
    limits = {'supply voltage':s.supply_v*s.voltage_headroom/math.sqrt(2),
        'amplifier RMS current':s.current_limit_rms/i}
    if zt.real > 0: limits['amplifier real power'] = math.sqrt(s.amp_real_power_w/(i*i*zt.real))
    if zp.real > 0: limits['piezo electrical power'] = math.sqrt(s.parallel_count*s.piezo_power_w/(i*i*zp.real))
    if s.piezo_voltage_limit > 0: limits['piezo voltage'] = s.piezo_voltage_limit/(i*abs(zp))
    return limits

def coverage(s):
    lo, hi = s.sweep_min_khz*1000, s.sweep_max_khz*1000
    if s.model == 'measured':
        lo, hi = max(lo,s.impedance_data[0][0]), min(hi,s.impedance_data[-1][0])
        if lo >= hi: raise ValueError('Sweep has no usable overlap with measured impedance coverage')
    return lo, hi

def calculate(s):
    validate(s)
    f=frequency(s); L=chosen_l(s,f)
    limits=electrical_limits(s,f,L)
    p=point(s,f,L,s.source_rms)
    unit=point(s,f,L,1)
    required=s.desired_piezo_rms/unit['piezo_rms']
    req=point(s,f,L,required)
    bound=min(limits,key=limits.get)
    capL=1/((2*math.pi*f)**2*s.capacitance_nf*1e-9*s.parallel_count)
    return dict(f=f,L=L,p=p,req=req,required=required,limits=limits,bound=bound,
                max_source=limits[bound],capL=capL)

def annotated_point(s,f,L):
    limits=electrical_limits(s,f,L)
    bound=min(limits,key=limits.get); ceiling=limits[bound]
    p=point(s,f,L,s.source_rms)
    envelope=point(s,f,L,ceiling)
    exceeded=[name for name,value in limits.items() if s.source_rms>value*(1+1e-12)]
    p.update(max_source_rms=ceiling,limiting_constraint=bound,
        exceeded_limits='; '.join(exceeded),within_entered_limits=not exceeded,
        piezo_voltage_rating_known=s.piezo_voltage_limit>0,
        within_generator_range=f<=s.generator_max_khz*1000,
        envelope_piezo_rms=envelope['piezo_rms'],envelope_current_rms=envelope['current_rms'],
        envelope_piezo_power_w=envelope['piezo_power_w'],envelope_center_peak_kpa=envelope['center_peak_kpa'])
    return p


def pressure_report(s,d):
    a=acoustic_parameters(s); p=d['p']; f=d['f']; target=s.pressure_target_bar*1e5
    unit=point(s,f,d['L'],1)
    peak=point(s,f,d['L'],d['max_source'])['center_peak_pa']
    bar=p['center_peak_bar']
    comparison='below' if bar<1.2 else ('within' if bar<=1.4 else 'above')
    lines=['','CENTER ACOUSTIC PRESSURE - '+s.pressure_model.upper(),
        f"  Selected acoustic mode: {a['mode']}; f0={a['f0']/1000:.4f} kHz",
        f"  Effective modal volume: {a['veff']*1e6:.4f} mL; acoustic Q={s.acoustic_q:g}",
        f"  Assumed coupling to selected mode at resonance: {s.coupling_percent:g}%" if s.pressure_model=='energy estimate' else '  Measured sensitivity replaces coupling/energy estimate.',
        f"  Resonant bank sensitivity: {a['sensitivity']/1000:.4g} kPa peak / V RMS",
        f"  Detuning response D(f): {p['acoustic_response']:.5g}",
        f"  At requested source: {p['center_peak_kpa']:.4g} kPa PEAK = {bar:.4g} bar PEAK",
        f"  RMS pressure: {p['center_rms_pa']/1000:.4g} kPa; peak-to-peak: {2*p['center_peak_kpa']:.4g} kPa",
        f"  Fraction of entered {s.pressure_target_bar:g} bar peak target: {100*p['pressure_target_ratio']:.2f}%",
        f'  Estimate is {comparison} the typical 1.2-1.4 bar peak SBSL benchmark.',
        f'  At entered electrical screening ceiling: {peak/1e5:.4g} bar peak (linear extrapolation).',
        '  Meeting the pressure benchmark does NOT establish stable SBSL.']
    if unit['center_peak_pa']>0:
        needed=target/unit['center_peak_pa']; req=point(s,f,d['L'],needed)
        lines += [f'  Source required for target: {needed:.4g} V RMS',
            f"  Piezo requirement: {req['piezo_rms']:.4g} V RMS; {req['current_rms']:.4g} A RMS",
            f"  Required piezo real input: {req['piezo_power_w']:.4g} W total",
            f"  Required amplifier real output: {req['source_power_w']:.4g} W",
            ('  Target meets specified numeric limits; piezo AC voltage rating remains UNKNOWN.' if s.piezo_voltage_limit==0 else '  Target passes entered electrical screening ONLY.') if needed<=d['max_source'] else '  ! Pressure target exceeds at least one entered electrical limit.']
    else: lines+=['  No finite drive reaches target with zero assumed coupling.']
    if s.pressure_model=='energy estimate':
        lines+=['  Sensitivity at this drive, holding electronics and Q fixed:']
        for eta in [0.1,1,10]:
            ss=replace(s,coupling_percent=eta)
            b=acoustic_point(ss,f,p['piezo_rms'])['center_peak_bar']
            lines.append(f'    Coupling {eta:g}% -> {b:.4g} bar peak (illustrative, not confidence bounds)')
    lines += ['  Default efficiency and acoustic Q are assumptions, not specifications.',
        '  Required voltages are mathematical extrapolations, NOT instructions to apply them.',
        '  Far from the selected acoustic mode, the one-mode voltage-response model is qualitative.',
        '  Do not add this modal gain twice if BVD already includes the same cavity mode.',
        '  Linear unloaded-field estimate: cavitation/bubble loading can change Q and pressure.',
        '  Center particle displacement is zero for ideal spherical radial modes.',
        '  Benchmark: Brenner et al., Rev. Mod. Phys. 74 (2002), p.435, DOI 10.1103/RevModPhys.74.425.']
    return lines

def report(s, *, sweep_data=None):
    d=calculate(s); p=d['p']; q=d['req']; f=d['f']; L=d['L']
    volume=4*math.pi*s.radius_mm**3/3/1000
    lines=['SONOLUMINESCENCE DESIGN WORKBENCH v'+VERSION,'PRELIMINARY MODEL - NOT A VERIFIED HARDWARE DESIGN','',
      f'Water sphere: radius {s.radius_mm:.4f} mm; volume {volume:.3f} mL',
      f'Sound speed: {s.sound_speed:.1f} m/s; boundary: {s.boundary}',
      'MODE ESTIMATES (l=0 radial modes have nonzero central pressure)']
    for name,l,hz in sorted(modes(s),key=lambda a:a[2]):
        lines.append(f'  {name:24s} l={l}: {hz/1000:8.3f} kHz')
    lines+=['Rigid static zero mode omitted. Angular m degeneracies not counted.',
      'Radial first excited is NOT necessarily the second-lowest mode overall.',
      '',f'TARGET: {f/1000:.4f} kHz ({s.target})',
      f'Piezo: {s.parallel_count} identical parallel unit(s), {s.capacitance_nf:g} nF each',
      f'Electrical model: {s.model}; Rp / Rm input: {s.piezo_resistance:g} ohm per unit',
      f'Modeled bank impedance: {p["piezo_z"].real:.4g} {p["piezo_z"].imag:+.4g}j ohm',
      f'Capacitance-only L estimate: {d["capL"]*1000:.4f} mH',
      f'Chosen series L: {L*1000:.4f} mH ({s.tuning})',
      f'Chosen-L / static-C resonance: {1/(2*math.pi*math.sqrt(L*s.capacitance_nf*1e-9*s.parallel_count))/1000:.3f} kHz' if L>0 else 'No series inductor selected.',
      '',f'AT REQUESTED AMPLIFIER OUTPUT {s.source_rms:.3f} V RMS (unclipped model)',
      f'  Piezo voltage: {p["piezo_rms"]:.3f} V RMS / {p["piezo_rms"]*2*math.sqrt(2):.3f} Vpp',
      f'  Series current: {p["current_rms"]:.4f} A RMS / {p["current_rms"]*math.sqrt(2):.4f} A peak',
      f'  Piezo real electrical input: {p["piezo_power_w"]:.4f} W total',
      f'  Coil copper / resistor loss: {p["coil_copper_w"]:.4f} / {p["resistor_w"]:.4f} W',
      f'  Inductor reactive voltage: {p["inductor_rms"]:.3f} V RMS',
      f'  Amplifier real output: {p["source_power_w"]:.4f} W; apparent output: {s.source_rms*p["current_rms"]:.4f} VA',
      f'  Total load phase: {p["phase_deg"]:+.2f} deg',
      '',f'REQUIREMENTS FOR {s.desired_piezo_rms:g} V RMS ACROSS PIEZO BANK',
      f'  Amplifier sine output: {d["required"]:.3f} V RMS',
      f'  Amplifier current: {q["current_rms"]:.4f} A RMS / {math.sqrt(2)*q["current_rms"]:.4f} A peak',
      f'  Amplifier real output: {q["source_power_w"]:.3f} W',
      f'  Minimum BTL supply by voltage: {d["required"]*math.sqrt(2)/s.voltage_headroom:.3f} V',
      f'  Generator input at {s.gain_db:g} dB gain: {d["required"]/10**(s.gain_db/20)*2*math.sqrt(2):.4f} Vpp',
      f'  Supply average current at entered voltage: {q["source_power_w"]/(s.efficiency*s.supply_v):.4f} A (excludes idle/transients)',
      '',f'MODEL SCREENING CEILING: {d["max_source"]:.3f} V RMS amplifier output',
      f'Limiting entered constraint: {d["bound"]}',
      'This ceiling does not include all component, thermal or stability limits.']
    if s.al_nh>0 and L>0:
        N=max(1,math.ceil(math.sqrt(L/(s.al_nh*1e-9))))
        b=q['inductor_rms']/(4.44288294*f*N*s.core_area_mm2*1e-6)
        lines += [f'Coil estimate: {N} turns at entered AL; rounded L={s.al_nh*1e-9*N*N*1000:.4f} mH',
                  f'Flux at desired piezo voltage, using selected L and {N} turns: ~{b:.4f} T peak',
                  'Remeasure rounded winding and enter its L. Check material losses and saturation independently.']
    else: lines += ['Coil turns unavailable: enter measured AL (nH/turn^2); zero means unknown.']
    lines+=pressure_report(s,d)
    if s.model == 'measured':
        lines += ['', 'MEASURED IMPEDANCE',
            f"  Source: {s.impedance_filename}; scope: {s.impedance_scope}; recorded count: {s.impedance_bank_count}",
            f"  Coverage: {s.impedance_data[0][0]/1000:g}–{s.impedance_data[-1][0]/1000:g} kHz; {len(s.impedance_data)} points",
            '  Linear interpolation of real/imaginary parts; no extrapolation.',
            '  Conditions: '+(s.impedance_notes or 'NOT RECORDED'),
            '  C0-only L is a separate reference; automatic tuning uses imported impedance.']
    lines += ['', 'INPUT PROVENANCE (user labels, not independent verification)']
    for key in Settings.__dataclass_fields__:
        if key in PROVENANCE_EXCLUDED: continue
        label = 'unknown' if key=='piezo_voltage_limit' and s.piezo_voltage_limit==0 else origin(s,key)
        note = s.provenance.get(key,{}).get('note','')
        lines.append(f'  {key}: {getattr(s,key)} [{label}]'+(' — '+note if note else ''))
    lines += ['  Unlabeled inputs default to assumed. Imported impedance is user-supplied measurement data.',
        '  Unknown piezo AC rating: cannot assess full electrical feasibility.' if s.piezo_voltage_limit==0 else
        '  Passing specified limits does not verify unspecified hardware or thermal limits.']
    if s.pressure_model=='energy estimate':
        lines += ['', 'ACOUSTIC SENSITIVITY (hypothetical Q changes, at fixed coupling and voltage)']
        for qfactor in [0.1,1,10]:
            qa=max(1,s.acoustic_q*qfactor)
            trial=replace(s,acoustic_q=qa)
            value=acoustic_point(trial,f,p['piezo_rms'])['center_peak_bar']
            lines.append(f'  Acoustic Q={qa:g}: {value:.4g} bar peak; not a hardware adjustment or uncertainty interval.')
    data=sweep(s) if sweep_data is None else sweep_data
    failures=[row for row in data if not row['within_entered_limits']]
    lines += ['', 'SWEEP LIMIT SCREENING',
        f"  Evaluated {len(data)} points from {data[0]['f_hz']/1000:g} to {data[-1]['f_hz']/1000:g} kHz; {len(failures)} exceed entered electrical limits.",
        '  Sampling may miss narrow peaks. Envelope is sinusoidal sizing, not a clipping simulation.']
    if failures:
        worst=max(failures,key=lambda row:s.source_rms/row['max_source_rms'])
        lines.append(f"  Worst sampled source/ceiling ratio: {s.source_rms/worst['max_source_rms']:.3g} at {worst['f_hz']/1000:.6g} kHz ({worst['limiting_constraint']}).")
    if s.model=='measured' and coverage(s)!=(s.sweep_min_khz*1000,s.sweep_max_khz*1000):
        lines.append('  Sweep clipped to measured impedance coverage; no extrapolation.')
    lines+=['','FLAGS / ASSUMPTIONS']
    if s.source_rms>d['max_source']: lines+=['! Requested source exceeds an entered limit; displayed values assume no clipping.']
    if d['required']>d['max_source']: lines+=['! Desired piezo voltage exceeds at least one entered operating limit.']
    if f>s.generator_max_khz*1000: lines+=['! Target exceeds entered signal-generator frequency ceiling.']
    if not s.sweep_min_khz*1000<=f<=s.sweep_max_khz*1000: lines+=['! Target lies outside plotted sweep.']
    if piezo_z(s,f).imag>=0 and s.tuning=='automatic': lines+=['! Piezo is resistive/inductive here: positive series L cannot cancel its reactance.']
    if s.piezo_voltage_limit==0: lines+=['! Piezo AC voltage limit UNKNOWN; power rating alone is insufficient.']
    if s.supply_v>26: lines+=['! Supply exceeds TPA3116D2 recommended maximum (26 V); generic model still calculated.']
    if s.supply_v<4.5: lines+=['! Supply below TPA3116D2 operating range; generic model still calculated.']
    lines+=['Rp/Rm and Q are assumptions until fitted to measured mounted impedance.',
      'A resonance-impedance upper bound is not an exact Rm or a minimum load resistance.',
      'Pressure depends on assumed/calibrated coupling and acoustic Q; electrical watts are not acoustic watts.',
      'No glass shell/neck/partial-fill model. Boundary choices are not guaranteed bounds.',
      'No Class-D output filter or switching model: verify board bandwidth/stability.',
      'BTL outputs float: neither output terminal is ground. Do not parallel stereo channels.',
      'Use low-voltage tests before power operation; insulation rating is not drive rating.']
    return '\n'.join(lines)

def sweep(s):
    d=calculate(s); L=d['L']
    # Fixed selected coil and fixed SOURCE amplitude throughout sweep.
    lo,hi=coverage(s)
    frequencies={lo+(hi-lo)*k/800 for k in range(801)}
    # Include exact target/acoustic peak and resolve a high-Q acoustic linewidth.
    f0=acoustic_parameters(s)['f0']
    for center,width in [(f0,f0/s.acoustic_q),(d['f'],max(d['f']/500,1))]:
        for k in range(-100,101):
            f=center+width*k/20
            if lo<=f<=hi: frequencies.add(f)
    if s.model=='measured': frequencies.update(row[0] for row in s.impedance_data if lo<=row[0]<=hi)
    return [annotated_point(s,f,L) for f in sorted(frequencies)]

def save_csv(s,path, *, sweep_data=None):
    keys=['f_hz','current_rms','piezo_rms','piezo_power_w','source_power_w','coil_copper_w','resistor_w','inductor_rms','total_impedance','phase_deg','center_peak_pa','center_rms_pa','center_peak_bar','acoustic_response','pressure_target_ratio']
    keys += ['max_source_rms','limiting_constraint','exceeded_limits','within_entered_limits','piezo_voltage_rating_known','within_generator_range','envelope_piezo_rms','envelope_current_rms','envelope_piezo_power_w','envelope_center_peak_kpa']
    data = sweep(s) if sweep_data is None else sweep_data
    with open(path,'w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=keys,extrasaction='ignore'); w.writeheader(); w.writerows(data)

FIELDS=[
 ('Sphere / acoustic model',[
 ('radius_mm','Inner water radius (mm)'),('sound_speed','Sound speed (m/s)'),
 ('boundary','Boundary',['pressure-release','rigid']),
 ('target','Drive target',['radial ground','radial first excited','manual']),('manual_khz','Manual / measured frequency (kHz)')]),
 ('Piezo bank - identical parallel units',[
 ('capacitance_nf','C0 per piezo (nF)'),('parallel_count','Parallel count'),('piezo_power_w','Power limit per piezo (W)'),
 ('piezo_voltage_limit','AC limit (V RMS); 0 = unknown'),('model','Impedance model',['capacitance','BVD','measured']),
 ('piezo_resistance','Rp / BVD Rm per piezo (ohm)'),('mechanical_khz','BVD mechanical series fr (kHz)'),('mechanical_q','BVD motional Q (assumed)')]),
 ('Matching coil / losses',[
 ('tuning','Inductor selection',['automatic','manual']),('inductance_mh','Manual inductor (mH)'),
 ('coil_resistance','Coil resistance (ohm)'),('series_resistance','External series resistor (ohm)'),
 ('al_nh','Measured AL (nH/turn^2); 0 unknown'),('core_area_mm2','Core effective area (mm^2)')]),
 ('Amplifier - one ideal BTL channel',[
 ('supply_v','DC supply (V)'),('voltage_headroom','Usable voltage fraction (0-1)'),
 ('current_limit_rms','Chosen output limit (A RMS)'),('amp_real_power_w','Chosen real output limit (W)'),
 ('efficiency','Assumed efficiency (0-1)'),('gain_db','Voltage gain (dB)'),
 ('source_rms','Requested source output (V RMS)'),('desired_piezo_rms','Desired piezo voltage (V RMS)')]),
 ('Center pressure / SBSL comparison',[
 ('acoustic_mode','Pressure mode',['follow target','radial ground','radial first excited']),
 ('acoustic_frequency_khz','Measured acoustic f0 (kHz); 0 ideal'),
 ('acoustic_q','Acoustic Q (assumed / measured)'),('coupling_percent','Resonant mode coupling (%)'),
 ('water_density','Water density (kg/m^3)'),('effective_volume_ml','Modal volume (mL); 0 ideal'),
 ('pressure_model','Pressure calculation',['energy estimate','calibrated']),
 ('sensitivity_kpa_per_v','Measured kPa peak / V RMS'),('pressure_target_bar','SBSL comparison (bar PEAK)')]),
 ('Sweep / generator',[
 ('generator_max_khz','Generator maximum (kHz)'),('sweep_min_khz','Sweep minimum (kHz)'),('sweep_max_khz','Sweep maximum (kHz)')])]

def gui(initial):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root=tk.Tk(); root.title('SBSL v'+VERSION+' | Acoustic & Electronics Designer'); root.geometry('1240x850'); root.minsize(930,650)
    style=ttk.Style(root); style.theme_use('clam')
    header=ttk.Frame(root,padding=10); header.pack(fill='x')
    ttk.Label(header,text='SBSL DESIGN WORKBENCH',font=('Arial',17,'bold')).pack(side='left')
    ttk.Label(header,text='Ideal cavity + electrical model | Validate on the bench').pack(side='right')
    main=ttk.Panedwindow(root,orient='horizontal'); main.pack(fill='both',expand=True,padx=10)
    left=ttk.Frame(main); right=ttk.Frame(main); main.add(left,weight=1); main.add(right,weight=3)
    controls=tk.Canvas(left,width=390,highlightthickness=0); bar=ttk.Scrollbar(left,orient='vertical',command=controls.yview)
    controls.configure(yscrollcommand=bar.set); bar.pack(side='right',fill='y'); controls.pack(side='left',fill='both',expand=True)
    form=ttk.Frame(controls); window=controls.create_window((0,0),window=form,anchor='nw')
    form.bind('<Configure>',lambda e: controls.configure(scrollregion=controls.bbox('all')))
    controls.bind('<Configure>',lambda e: controls.itemconfigure(window,width=e.width))
    variables={}
    for title,fields in FIELDS:
        box=ttk.LabelFrame(form,text=title,padding=7); box.pack(fill='x',pady=5)
        box.columnconfigure(1,weight=1)
        for row,item in enumerate(fields):
            key,label=item[:2]; var=tk.StringVar(value=str(getattr(initial,key))); variables[key]=var
            ttk.Label(box,text=label).grid(row=row,column=0,sticky='w',pady=3)
            widget=ttk.Combobox(box,textvariable=var,values=item[2],state='readonly',width=17) if len(item)==3 else ttk.Entry(box,textvariable=var,width=17)
            widget.grid(row=row,column=1,sticky='ew',padx=6)
    book=ttk.Notebook(right); book.pack(fill='both',expand=True)
    results=ttk.Frame(book); plots=ttk.Frame(book); helpframe=ttk.Frame(book)
    comparison=ttk.Frame(book,padding=8)
    book.add(results,text='Design results'); book.add(plots,text='Frequency sweep')
    book.add(comparison,text='Impedance comparison'); book.add(helpframe,text='Model / instructions')
    def text_widget(parent):
        t=tk.Text(parent,wrap='word',font=('Courier',11),padx=12,pady=12)
        b=ttk.Scrollbar(parent,command=t.yview); t.configure(yscrollcommand=b.set)
        b.pack(side='right',fill='y'); t.pack(fill='both',expand=True); return t
    output=text_widget(results); helptext=text_widget(helpframe); helptext.insert('1.0',__doc__); helptext.configure(state='disabled')
    plot=tk.Canvas(plots,bg='#101c2d',highlightthickness=0); plot.pack(fill='both',expand=True)
    status=tk.StringVar(value='Change parameters, then Calculate. Scroll the left panel for all settings.')
    ttk.Label(root,textvariable=status,padding=6).pack(side='bottom',fill='x')
    buttons=ttk.Frame(root,padding=8); buttons.pack(side='bottom',fill='x')
    state={'settings':initial}
    last_sweep = None
    def read():
        values={}
        for k,v in variables.items():
            old=getattr(initial,k); values[k]=v.get() if isinstance(old,str) else float(v.get())
        obj=replace(state['settings'], **values); validate(obj); obj.parallel_count=int(obj.parallel_count); return obj

    comparison_tools = ttk.Frame(comparison)
    comparison_tools.pack(fill='x')
    ttk.Label(comparison_tools, text='Comparison model').pack(side='left')
    comparison_model = tk.StringVar(value=initial.model if initial.model in COMPARISON_MODELS else 'capacitance')
    ttk.Combobox(comparison_tools, textvariable=comparison_model, values=COMPARISON_MODELS,
                 state='readonly', width=14).pack(side='left', padx=6)
    comparison_summary = tk.StringVar()
    ttk.Label(comparison, textvariable=comparison_summary, wraplength=480).pack(anchor='w', pady=6)
    chart = tk.Canvas(comparison, bg='#101c2d', highlightthickness=0, width=300, height=200)
    chart.pack(fill='both', expand=True)
    comparison_rows = []

    def clear_comparison(*args):
        nonlocal comparison_rows
        comparison_rows = []
        comparison_summary.set('Click Compare to use the current settings.' if state['settings'].impedance_data
                               else 'Load settings with impedance samples or use Import impedance.')
        chart.delete('all')

    def draw_comparison(event=None):
        if not comparison_rows:
            return
        chart.delete('all')
        width, height = chart.winfo_width(), chart.winfo_height()
        if width < 180 or height < 170:
            return
        left, right = 80, width - 28
        low_hz, high_hz = comparison_rows[0][0], comparison_rows[-1][0]
        def x_at(f):
            return left + (f - low_hz) / (high_hz - low_hz) * (right - left)

        for panel, (component, title) in enumerate((('real', 'Resistance R'), ('imag', 'Reactance X'))):
            top = panel * (height - 25) / 2 + 32
            bottom = (panel + 1) * (height - 25) / 2 - 22
            measured = [getattr(z, component) for _, z, _ in comparison_rows]
            modeled = [getattr(z, component) for _, _, z in comparison_rows]
            low, high = min(min(measured), min(modeled)), max(max(measured), max(modeled))
            margin = (high - low) * 0.05 or max(abs(low) * 0.05, 1.0)
            low, high = low - margin, high + margin
            def y_at(value):
                return bottom - (value - low) / (high - low) * (bottom - top)

            chart.create_text(left, top - 16, text=title + ' (bank Ω)', anchor='w', fill='white')
            for value in (low, (low + high) / 2, high):
                y = y_at(value)
                chart.create_line(left, y, right, y, fill='#304359')
                chart.create_text(left - 5, y, text=f'{value:.4g}', anchor='e', fill='#c7d3e1')
            line = []
            for (f, _, _), model_value in zip(comparison_rows, modeled):
                line.extend((x_at(f), y_at(model_value)))
            chart.create_line(*line, fill='#ffce70', width=2)
            for (f, _, _), sample in zip(comparison_rows, measured):
                x, y = x_at(f), y_at(sample)
                chart.create_oval(x-2, y-2, x+2, y+2, fill='#67d8ff', outline='')
            for tick in range(3):
                f = low_hz + (high_hz - low_hz) * tick / 2
                chart.create_text(x_at(f), bottom + 11, text=f'{f/1000:.5g}', fill='#c7d3e1')
        chart.create_text((left + right) / 2, height - 12, text='Frequency (kHz)', fill='white')

    def refresh_comparison():
        nonlocal comparison_rows
        clear_comparison()
        try:
            s = read()
            model = comparison_model.get()
            comparison_rows, rms_error = compare_impedance(s, model)
        except (ValueError, OverflowError, ZeroDivisionError) as e:
            comparison_summary.set(str(e))
            return
        comparison_summary.set(f'{len(comparison_rows)} samples · Complex RMS error {rms_error:.4g} Ω\n'
                               f'Measured points (dots) · {model} at sample frequencies (line)')
        draw_comparison()

    ttk.Button(comparison_tools, text='Compare', command=refresh_comparison).pack(side='left')
    comparison_model.trace_add('write', clear_comparison)
    for var in variables.values():
        var.trace_add('write', clear_comparison)
    chart.bind('<Configure>', draw_comparison)
    clear_comparison()
    def draw():
        if last_sweep is None:
            return
        s, data = last_sweep
        target=frequency(s)/1000; flo,fhi=coverage(s)
        plot.delete('all'); width=max(plot.winfo_width(),500); height=max(plot.winfo_height(),350)
        for idx,(key,title,color) in enumerate([('piezo_rms','Piezo voltage (V RMS)','#67d8ff'),('current_rms','Series current (A RMS)','#ffce70'),('piezo_power_w','Piezo real electrical input (W)','#a5df9f'),('center_peak_kpa','Center pressure (kPa PEAK)','#dda8ff')]):
            top=25+idx*(height-40)/4; bottom=top+(height-40)/4-45; x0=70; x1=width-25
            envelope_key='envelope_'+key
            ymax=max(max(max(p[key],p[envelope_key]) for p in data)*1.1,1e-9)
            if key=='center_peak_kpa': ymax=max(ymax,155,s.pressure_target_bar*110)
            def xx(f): return x0+(f-flo)/(fhi-flo)*(x1-x0)
            plot.create_text(x0,top,anchor='w',text=title+' | fixed source and coil',fill='white')
            y0=top+20
            for j in range(4):
                y=bottom-j*(bottom-y0)/3
                plot.create_line(x0,y,x1,y,fill='#304359')
                plot.create_text(x0-6,y,anchor='e',text=f'{ymax*j/3:.3g}',fill='#c7d3e1')
            if key=='center_peak_kpa':
                ya=bottom-140/ymax*(bottom-y0); yb=bottom-120/ymax*(bottom-y0)
                plot.create_rectangle(x0,ya,x1,yb,fill='#354d3b',outline='')
                yy=bottom-s.pressure_target_bar*100/ymax*(bottom-y0)
                plot.create_line(x0,yy,x1,yy,fill='#ffffff',dash=(2,4))
                plot.create_text(x1,top,anchor='e',text='Green: typical 120-140 kPa',fill='#a5df9f')
            for left,right in zip(data,data[1:]):
                if not left['within_entered_limits'] or not right['within_entered_limits']:
                    plot.create_rectangle(xx(left['f_hz']),y0,xx(right['f_hz']),bottom,fill='#522f3a',outline='')
            envelope=[]
            for p in data: envelope.extend((xx(p['f_hz']),bottom-p[envelope_key]/ymax*(bottom-y0)))
            plot.create_line(*envelope,fill='#aab7c8',width=1,dash=(3,3))
            pts=[]
            for p in data: pts.extend((xx(p['f_hz']),bottom-p[key]/ymax*(bottom-y0)))
            plot.create_line(*pts,fill=color,width=2)
            if flo<=target*1000<=fhi:
                x=xx(target*1000); plot.create_line(x,y0,x,bottom,fill='#ff7995',dash=(4,3))
            for j in range(6):
                f=(flo+(fhi-flo)*j/5)/1000
                plot.create_text(xx(f*1000),bottom+14,text=f'{f:.1f}',fill='#c7d3e1')
        plot.create_text(width-25,height-8,anchor='e',text='kHz | solid: requested; dashed: limit envelope; red: exceeds limits; pink: target',fill='#c7d3e1')
    def calculate_click():
        nonlocal last_sweep
        try:
            s=read()
            data=sweep(s)
            result=report(s, sweep_data=data)
            state['settings']=s
            last_sweep = s, data
            output.configure(state='normal'); output.delete('1.0','end'); output.insert('1.0',result); output.configure(state='disabled'); draw()
            status.set('Calculated. Plot uses fixed chosen L; electrical limits are flagged, not simulated as clipping.')
        except (ValueError,OverflowError,ZeroDivisionError) as e:
            if last_sweep is None:
                plot.delete('all')
                plot.create_text(20,30,anchor='nw',width=450,text=str(e),fill='white')
            messagebox.showerror('Check inputs',str(e))
    def export(kind):
        try:
            s=read(); ext={'settings':'.json','report':'.txt','sweep':'.csv'}[kind]
            path=filedialog.asksaveasfilename(defaultextension=ext,initialfile='sbsl_'+kind+ext)
            if not path:return
            if kind=='settings': Path(path).write_text(json.dumps(asdict(s),indent=2))
            elif kind=='report': Path(path).write_text(report(s))
            else: save_csv(s,path)
            status.set('Saved '+path)
        except Exception as e: messagebox.showerror('Export failed',str(e))
    def load():
        path=filedialog.askopenfilename(filetypes=[('Settings','*.json')])
        if path:
            try:
                s=Settings(**json.loads(Path(path).read_text())); validate(s)
                state['settings']=s
                for k,var in variables.items(): var.set(str(getattr(s,k)))
                calculate_click()
            except Exception as e: messagebox.showerror('Invalid settings',str(e))
    def volume():
        from tkinter.simpledialog import askfloat
        ml=askfloat('Set volume','Completely filled spherical water volume (mL):',initialvalue=200,minvalue=0.0001)
        if ml is not None: variables['radius_mm'].set(f'{(3*ml*1000/(4*math.pi))**(1/3):.7f}'); calculate_click()
    def provenance_dialog():
        top=tk.Toplevel(root); top.title('Input provenance'); top.geometry('700x270')
        keys=sorted(variables)
        selected=tk.StringVar(value='acoustic_q'); statusvar=tk.StringVar(); notevar=tk.StringVar()
        ttk.Label(top,text='Labels document your evidence; they do not verify an input.').pack(pady=8)
        chooser=ttk.Combobox(top,textvariable=selected,values=keys,state='readonly',width=40); chooser.pack()
        ttk.Combobox(top,textvariable=statusvar,values=PROVENANCE_STATES,state='readonly').pack(pady=8)
        ttk.Label(top,text='Measurement conditions / datasheet reference / assumption note').pack()
        ttk.Entry(top,textvariable=notevar,width=85).pack(pady=8)
        def show(event=None):
            item=state['settings'].provenance.get(selected.get(),{})
            statusvar.set(item.get('status','assumed')); notevar.set(item.get('note',''))
        def save():
            metadata=dict(state['settings'].provenance)
            metadata[selected.get()]={'status':statusvar.get(),'note':notevar.get()}
            state['settings']=replace(state['settings'],provenance=metadata)
            status.set('Provenance saved for '+selected.get()+'. Save settings to retain it.')
        chooser.bind('<<ComboboxSelected>>',show); show()
        ttk.Button(top,text='Save label / note',command=save).pack(pady=8)
    def import_dialog():
        from tkinter.simpledialog import askstring
        path=filedialog.askopenfilename(filetypes=[('Impedance CSV','*.csv')])
        if not path:return
        scope=askstring('Measurement scope','Enter bank or per piezo:',initialvalue='bank',parent=root)
        if scope is None:return
        notes=askstring('Measurement conditions','Mounting, water fill, temperature, drive level, fixture correction:',parent=root)
        if notes is None:return
        try:
            # Allow importing before choosing the measured model, or replacing its old data.
            values={k:(v.get() if isinstance(getattr(initial,k),str) else float(v.get())) for k,v in variables.items()}
            candidate=replace(state['settings'],**values)
            imported=import_impedance(candidate,path,scope.strip(),notes)
            state['settings']=imported; variables['model'].set('measured')
            status.set('Imported '+str(len(imported.impedance_data))+' impedance points. Set drive/acoustic frequencies within coverage, then Calculate.')
        except (ValueError,OSError) as e: messagebox.showerror('Import failed',str(e))
    ttk.Button(buttons,text='Input provenance',command=provenance_dialog).pack(side='left',padx=3)
    ttk.Button(buttons,text='Import impedance',command=import_dialog).pack(side='left',padx=3)
    ttk.Button(buttons,text='Calculate' ,command=calculate_click).pack(side='left',padx=3)
    ttk.Button(buttons,text='Set volume...',command=volume).pack(side='left',padx=3)
    ttk.Button(buttons,text='Load settings',command=load).pack(side='left',padx=3)
    for kind in ['settings','report','sweep']:
        ttk.Button(buttons,text='Save '+kind,command=lambda k=kind:export(k)).pack(side='left',padx=3)

    ringdown = ttk.Frame(book, padding=12)
    book.add(ringdown, text='Ringdown')
    ringdown.columnconfigure(0, weight=1)
    ringdown_path = tk.StringVar()
    ringdown_frequency = tk.StringVar()
    fit_preview = tk.StringVar()
    current_fit = None

    def browse_ringdown():
        path = filedialog.askopenfilename(parent=root, title='Select ringdown envelope',
                                          filetypes=[('Ringdown CSV', '*.csv'), ('All files', '*')])
        if path:
            ringdown_path.set(path)

    def clear_fit(*args):
        nonlocal current_fit
        current_fit = None
        fit_preview.set('')
        apply_button.state(['disabled'])

    def preview_ringdown():
        nonlocal current_fit
        clear_fit()
        if not ringdown_path.get():
            fit_preview.set('Choose the ringdown CSV file first.')
            return
        try:
            frequency_hz = float(ringdown_frequency.get())
        except ValueError:
            fit_preview.set('Enter the measured oscillation frequency in Hz.')
            return
        try:
            current_fit = fit_ringdown(ringdown_path.get(), frequency_hz)
        except (ValueError, OSError, csv.Error, OverflowError) as e:
            fit_preview.set(str(e))
            return
        fit_preview.set(ringdown_summary(current_fit))
        apply_button.state(['!disabled'])

    def apply_preview():
        if current_fit is None:
            return
        fitted = apply_ringdown(state['settings'], current_fit, ringdown_path.get())
        state['settings'] = fitted
        for key in ('acoustic_q', 'acoustic_frequency_khz'):
            variables[key].set(str(getattr(fitted, key)))
        apply_button.state(['disabled'])
        status.set('Applied ringdown Q and acoustic resonance. Click Calculate to refresh the design results.')

    ttk.Label(ringdown, text='CSV with time_ms and amplitude (positive linear envelope)').grid(
        row=0, column=0, columnspan=2, sticky='w')
    ttk.Entry(ringdown, textvariable=ringdown_path, width=24).grid(row=1, column=0, sticky='ew', pady=(3, 10))
    ttk.Button(ringdown, text='Browse…', command=browse_ringdown).grid(row=1, column=1, padx=(6, 0), pady=(3, 10))
    ttk.Label(ringdown, text='Measured oscillation frequency (Hz)').grid(row=2, column=0, columnspan=2, sticky='w')
    ttk.Entry(ringdown, textvariable=ringdown_frequency, width=18).grid(row=3, column=0, sticky='w', pady=(3, 10))
    actions = ttk.Frame(ringdown)
    actions.grid(row=4, column=0, columnspan=2, sticky='w')
    ttk.Button(actions, text='Preview fit', command=preview_ringdown).pack(side='left')
    apply_button = ttk.Button(actions, text='Apply Q and resonance', command=apply_preview, state='disabled')
    apply_button.pack(side='left', padx=6)
    ttk.Label(ringdown, textvariable=fit_preview, justify='left', wraplength=440).grid(
        row=5, column=0, columnspan=2, sticky='w', pady=12)
    ringdown_path.trace_add('write', clear_fit)
    ringdown_frequency.trace_add('write', clear_fit)

    plot.bind('<Configure>',lambda e:draw())
    calculate_click(); root.mainloop()

def self_test():
    s=Settings(); d=calculate(s)
    assert abs(4*math.pi*s.radius_mm**3/3/1000-200)<1e-8
    assert abs(modes(s)[1][2]/modes(s)[0][2]-2)<1e-12
    assert abs(frequency(replace(s,radius_mm=2*s.radius_mm))*2-frequency(s))<1e-8
    for x in [4.4934094579,7.7252518369]: assert abs(x*math.cos(x)-math.sin(x))<1e-8
    s=replace(s,target='manual',manual_khz=40)
    d=calculate(s); assert abs(d['capL']*1000-1.86252176)<1e-6
    assert abs(d['p']['phase_deg'])<1e-10
    assert abs(piezo_z(replace(s,parallel_count=2),40000)*2-piezo_z(s,40000))<1e-10
    p=d['p']; assert abs(p['source_power_w']-p['piezo_power_w']-p['coil_copper_w']-p['resistor_w'])<1e-10
    b=replace(s,model='BVD'); zb=piezo_z(b,40000)
    expected=1/(1/b.piezo_resistance+1j*2*math.pi*40000*b.capacitance_nf*1e-9)
    assert abs(zb-expected)<1e-8
    assert calculate(b)['L']<0.00001 # mechanical resonance invalidates C0-only tuning
    for key,val in [('radius_mm',0),('parallel_count',1.5),('efficiency',2),('source_rms',float('nan'))]:
        try: validate(replace(s,**{key:val}))
        except ValueError: pass
        else: raise AssertionError('Missing validation: '+key)
    # Sweep at fixed L, test request/achieved voltage inversion and zero drive.
    q=calculate(s); assert abs(q['req']['piezo_rms']-s.desired_piezo_rms)<1e-10
    assert calculate(replace(s,source_rms=0))['p']['piezo_power_w']==0
    assert len(sweep(s))>=801
    # Acoustic energy normalization and unit tests.
    astate=Settings(); ap=acoustic_parameters(astate); f0=ap['f0']
    rr=astate.radius_mm*1e-3
    assert abs(ap['veff']-2*rr**3/math.pi)<1e-14
    pa=acoustic_point(astate,f0,1)['center_peak_pa']
    energy=pa*pa*ap['veff']/(2*astate.water_density*astate.sound_speed**2)
    assert abs(2*math.pi*f0*energy/astate.acoustic_q-astate.coupling_percent/100*ap['conductance'])<1e-12
    assert abs(acoustic_point(astate,f0,2)['center_peak_pa']/pa-2)<1e-12
    assert abs(acoustic_point(replace(astate,coupling_percent=4),f0,1)['center_peak_pa']/pa-2)<1e-12
    assert acoustic_point(replace(astate,coupling_percent=0),f0,1)['center_peak_pa']==0
    assert acoustic_point(astate,1.1*f0,1)['acoustic_response']<0.1
    cal=replace(astate,pressure_model='calibrated',sensitivity_kpa_per_v=10)
    assert abs(acoustic_point(cal,f0,13)['center_peak_bar']-1.3)<1e-12
    assert 'No finite drive' in report(replace(astate,coupling_percent=0))
    assert Settings(**{'radius_mm':36.28}).coupling_percent==1 # old JSON compatible
    test_ringdown()
    test_measurement_update()
    test_impedance_comparison()
    print('PASS: acoustic energy normalization, pressure/voltage scaling, efficiency scaling, zero coupling, detuning, calibration, old settings.')
    print('PASS: cavity roots/scaling, LC tuning, BVD resonance, parallel scaling, power balance, target inversion, validation, sweep.')

def test_impedance_comparison():
    # Neither the drive nor the acoustic resonance is in measurement coverage.
    bank = replace(Settings(), model='BVD', parallel_count=2, impedance_bank_count=2,
                   target='manual', manual_khz=10, acoustic_frequency_khz=60)
    frequencies = [30250, 40000, 43750]
    capacitor = replace(bank, model='capacitance')
    predictions = [piezo_z(capacitor, f) for f in frequencies]
    offsets = [3+4j, -3-4j, 0j]
    observations = [z+offset for z, offset in zip(predictions, offsets)]
    bank.impedance_data = [[f, z.real, z.imag] for f, z in zip(frequencies, observations)]
    rows, rms = compare_impedance(bank, 'capacitance')
    assert rows == list(zip(frequencies, observations, predictions))
    assert math.isclose(rms, math.sqrt(50/3))
    assert bank.model == 'BVD'

    # An individual piezo has twice the impedance of this two-unit bank.
    single = replace(bank, model='measured', impedance_scope='per piezo',
                     impedance_data=[[f, 2*r, 2*x] for f, r, x in bank.impedance_data])
    assert compare_impedance(single, 'capacitance') == (rows, rms)
    assert single.model == 'measured'

    bvd = [piezo_z(bank, f) for f in frequencies]
    exact = replace(bank, impedance_data=[[f, z.real, z.imag] for f, z in zip(frequencies, bvd)])
    rows, rms = compare_impedance(exact, 'BVD')
    assert rows == list(zip(frequencies, bvd, bvd)) and rms == 0
    for invalid in [replace(bank, impedance_data=[]), replace(bank, parallel_count=3)]:
        try:
            compare_impedance(invalid, 'capacitance')
        except ValueError:
            pass
        else:
            raise AssertionError('Comparison accepted missing or mismatched bank measurements')
    print('PASS: measured vs modeled bank impedance, complex RMS error, scope and count checks.')


def test_measurement_update():
    import tempfile
    def rejects(action):
        try: action()
        except ValueError: return
        raise AssertionError('Invalid input was accepted')
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/'fixture.csv'
        path.write_text('f_hz,r_ohm,x_ohm\n50000,40,-60\n30000,20,-100\n')
        base=replace(Settings(),target='manual',manual_khz=40,acoustic_frequency_khz=40,
            parallel_count=2,sweep_min_khz=20,sweep_max_khz=60)
        measured=import_impedance(base,path,notes='synthetic test data')
        assert piezo_z(measured,40000)==complex(30,-80)
        assert piezo_z(measured,30000)==complex(20,-100)
        # Uneven spacing and a change in slope distinguish the two brackets.
        uneven=replace(measured,impedance_data=[(30000,20,-100),[35000,40,-60],(50000,10,0)])
        assert piezo_z(uneven,32500)==complex(30,-80)
        assert piezo_z(uneven,35000)==complex(40,-60)
        assert piezo_z(uneven,42500)==complex(25,-30)
        assert piezo_z(uneven,50000)==complex(10,0)
        rejects(lambda: piezo_z(uneven,50001))
        assert abs(chosen_l(measured,40000)-80/(2*math.pi*40000))<1e-15
        single=import_impedance(base,path,'per piezo')
        assert piezo_z(single,40000)==complex(15,-40)
        rejects(lambda: validate(replace(measured,parallel_count=3)))
        rejects(lambda: piezo_z(measured,29000))
        rejects(lambda: acoustic_parameters(replace(measured,acoustic_frequency_khz=20)))
        points=sweep(measured)
        assert points[0]['f_hz']==30000 and points[-1]['f_hz']==50000
        export_path=Path(directory)/'previous.csv'
        save_csv(measured,export_path,sweep_data=points)
        original_export=export_path.read_bytes()
        rejects(lambda: save_csv(replace(measured,sweep_min_khz=60,sweep_max_khz=70),export_path))
        assert export_path.read_bytes()==original_export
        labels={'acoustic_q':{'status':'measured','note':'ringdown test'}}
        restored=Settings(**json.loads(json.dumps(asdict(replace(measured,provenance=labels)))))
        assert restored.impedance_data==measured.impedance_data and origin(restored,'acoustic_q')=='measured'
        assert origin(restored,'coupling_percent')=='assumed'
        assert 'cannot assess full electrical feasibility' in report(restored)
        path.write_text('f_hz,z_ohm,phase_deg\n30000,100,-60\n50000,100,0\n')
        polar=import_impedance(base,path)
        assert abs(piezo_z(polar,30000)-complex(50,-50*math.sqrt(3)))<1e-10
        for body in ['f_hz,r_ohm,x_ohm\n30000,20,-30\n30000,30,-40\n',
            'f_hz,r_ohm,x_ohm\n30000,-2,-30\n40000,3,-40\n',
            'f_hz,r_ohm,x_ohm\n30000,nan,-30\n40000,3,-40\n',
            'f_hz,r_ohm,x_ohm\n30000,2,-30\n',
            'frequency,R,X\n30000,2,-30\n40000,3,-40\n']:
            path.write_text(body); rejects(lambda: import_impedance(base,path))
        # A drive that is acceptable off resonance may exceed current nearby.
        circuit=replace(Settings(),target='manual',manual_khz=30,tuning='manual',
            inductance_mh=1.86252176,source_rms=1,current_limit_rms=0.01,
            sweep_min_khz=30,sweep_max_khz=45)
        assert annotated_point(circuit,30000,0.00186252176)['within_entered_limits']
        over=annotated_point(circuit,40000,0.00186252176)
        assert not over['within_entered_limits'] and over['limiting_constraint']=='amplifier RMS current'
        assert math.isclose(over['envelope_current_rms'],0.01,rel_tol=1e-10)
        known=replace(circuit,piezo_voltage_limit=0.5)
        row=annotated_point(known,40000,0.00186252176)
        assert row['limiting_constraint']=='piezo voltage'
        assert math.isclose(row['envelope_piezo_rms'],0.5,rel_tol=1e-10)
        save_csv(circuit,Path(directory)/'sweep.csv')
        with open(Path(directory)/'sweep.csv') as stream:
            exported=list(csv.DictReader(stream))
        assert any(row['within_entered_limits']=='False' for row in exported)
        assert all(row['piezo_voltage_rating_known']=='False' for row in exported)
    print('PASS: measured CSV formats, interpolation, scope, coverage, rejection, JSON provenance, sweep limit crossing and envelope.')


def test_ringdown():
    import tempfile

    def expect_rejection(path, frequency):
        try:
            fit_ringdown(path, frequency)
        except ValueError:
            return
        raise AssertionError(f'Accepted invalid ringdown input at {frequency} Hz: {path.read_text()}')

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'decay.csv'
        header = 'time_ms,amplitude\n'
        times = [0, 0.25, 1, 2.75, 5.25]
        frequency = 20000
        natural_hz = math.hypot(frequency, 1/(2*math.pi*0.002))
        for offset, scale in [(0, 1), (123456, 7)]:
            path.write_text(header + ''.join(f'{t+offset},{scale*math.exp(-t/2)}\n' for t in times))
            fit = fit_ringdown(path, frequency)
            assert fit.sample_count == len(times) and fit.frequency_hz == frequency
            assert math.isclose(fit.tau_ms, 2) and math.isclose(fit.r_squared, 1)
            assert math.isclose(fit.natural_hz, natural_hz)
            assert math.isclose(fit.acoustic_q, math.pi*natural_hz*0.002)

        initial = Settings(target='manual', manual_khz=15, pressure_model='calibrated',
                           sensitivity_kpa_per_v=4, provenance={'radius_mm': {'status': 'datasheet'}})
        original = asdict(initial)
        updated = apply_ringdown(initial, fit, path)
        assert updated.acoustic_q == fit.acoustic_q
        assert updated.acoustic_frequency_khz == fit.natural_hz / 1000
        for key in ('acoustic_q', 'acoustic_frequency_khz'):
            assert origin(updated, key) == 'measured' and updated.provenance[key]['note']
        assert updated.provenance['radius_mm'] == original['provenance']['radius_mm']
        assert replace(updated, acoustic_q=initial.acoustic_q,
                       acoustic_frequency_khz=initial.acoustic_frequency_khz,
                       provenance=initial.provenance) == initial
        assert asdict(initial) == original
        restored = Settings(**json.loads(json.dumps(asdict(updated))))
        validate(restored)
        assert restored == updated
        for invalid_frequency in [0, -1, float('inf'), float('nan'), 1]:  # 1 Hz implies Q < 1
            expect_rejection(path, invalid_frequency)

        # The log-envelope residuals [+0.1, -0.2, +0.1] leave the slope at -1/ms.
        path.write_text(header + ''.join(f'{i},{math.exp(y)}\n' for i, y in enumerate([0.1, -1.2, -1.9])))
        noisy = fit_ringdown(path, frequency)
        assert math.isclose(noisy.tau_ms, 1) and math.isclose(noisy.r_squared, 2/2.06)
        for body in ['0,2\n1,1\n', '0,1\n1,1\n2,1\n', '0,1\n1,2\n2,3\n',
                     '0,4\n1,2\n1,1\n', '0,4\n2,2\n1,1\n', '0,4\n1,2\n2,0\n',
                     '0,4\n1,2\n2,-1\n', '0,4\n1,nan\n2,1\n', '0,4\n1,2\ninf,1\n']:
            path.write_text(header + body)
            expect_rejection(path, frequency)
        path.write_text('seconds,amplitude\n0,4\n1,2\n2,1\n')
        expect_rejection(path, frequency)
    print('PASS: ringdown decay time, resonance, Q, fit quality, validation and saved provenance.')


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--report',action='store_true'); parser.add_argument('--config')
    parser.add_argument('--radius-mm',type=float); parser.add_argument('--frequency-khz',type=float)
    parser.add_argument('--csv'); parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--ringdown-csv', metavar='PATH', help='Fit a time_ms,amplitude envelope CSV')
    parser.add_argument('--ringdown-frequency-hz', type=float, metavar='HZ',
                        help='Measured oscillation frequency during free decay')
    parser.add_argument('--apply-ringdown', action='store_true',
                        help='Use fitted acoustic Q and resonance for --report, --csv, or --save-config')
    parser.add_argument('--impedance-csv',help='Import f_hz,r_ohm,x_ohm or f_hz,z_ohm,phase_deg')
    parser.add_argument('--compare-impedance', choices=COMPARISON_MODELS,
        help='Print RMS complex bank impedance error at the imported sample frequencies')
    parser.add_argument('--impedance-scope',choices=['bank','per piezo'],default='bank')
    parser.add_argument('--measurement-notes',default='')
    parser.add_argument('--save-config',help='Save settings including embedded impedance and provenance')
    args=parser.parse_args()
    if args.self_test: self_test(); return
    if bool(args.ringdown_csv) != (args.ringdown_frequency_hz is not None):
        parser.error('--ringdown-csv and --ringdown-frequency-hz must be supplied together')
    if args.apply_ringdown and not (args.ringdown_csv and (args.save_config or args.report or args.csv)):
        parser.error('--apply-ringdown requires a ringdown CSV and --report, --csv, or --save-config')
    try:
        s=Settings(**json.loads(Path(args.config).read_text())) if args.config else Settings()
        if args.radius_mm is not None: s.radius_mm=args.radius_mm
        if args.frequency_khz is not None: s.target='manual'; s.manual_khz=args.frequency_khz
        if args.impedance_csv:
            s=import_impedance(s,args.impedance_csv,args.impedance_scope,args.measurement_notes)
        validate(s)
        if args.ringdown_csv:
            fit = fit_ringdown(args.ringdown_csv, args.ringdown_frequency_hz)
            print(ringdown_summary(fit))
            if args.apply_ringdown:
                s = apply_ringdown(s, fit, args.ringdown_csv)
        if args.compare_impedance:
            rows, rms_error = compare_impedance(s, args.compare_impedance)
            print(f'Bank impedance comparison against {args.compare_impedance} model')
            print(f'{len(rows)} samples from {rows[0][0]:g} to {rows[-1][0]:g} Hz '
                  f'(input scope: {s.impedance_scope}, parallel count: {s.parallel_count:g})')
            print(f'RMS complex impedance error: {rms_error:.6g} ohm')
    except (OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    if args.save_config: Path(args.save_config).write_text(json.dumps(asdict(s),indent=2))
    data = sweep(s) if args.csv else None
    if args.csv: save_csv(s,args.csv, sweep_data=data)
    if args.report: print(report(s, sweep_data=data))
    elif not args.csv and not args.save_config:
        if args.compare_impedance or args.ringdown_csv:
            return
        try: gui(s)
        except ImportError: parser.exit(1,'GUI requires Tkinter. Use --report or install Tk support.\n')
        except Exception as e: parser.exit(1,f'GUI could not start: {e}\nUse --report on a machine without a display.\n')

if __name__=='__main__': main()
