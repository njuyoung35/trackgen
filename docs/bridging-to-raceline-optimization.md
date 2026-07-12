# Bridging to Raceline‑Optimization

## 1. Submodule Setup

Add the optimizer as a **git submodule** (pinned version):

```bash
git submodule add https://github.com/CL2-UWaterloo/Raceline-Optimization.git vendor/raceline-optimization
cd vendor/raceline-optimization
git checkout <stable-commit-hash>   # optional: pin a known working commit
```

Create the **Conda environment** (Python 3.8):

```bash
conda create --prefix ./vendor/raceline-optimization/.conda python=3.8
conda activate ./vendor/raceline-optimization/.conda
pip install -r requirements.txt
```

---

## 2. Input Format

The optimizer expects a **reference track CSV** with columns:
```
x_m, y_m, w_tr_right, w_tr_left
```

- `w_tr_right` = distance from centerline to right boundary  
- `w_tr_left`  = distance from centerline to left boundary

No header row — just numeric values (meters).

---

## 3. Vehicle Parameters

The optimizer reads vehicle dynamics from `params/f110.ini`.  
We store our master copy at **`config/vehicle/f110.ini`** (a full copy of the vendor's template with Roboracer‑specific values).

**How it works:**

1. **Pre‑run**: Load `config/vehicle/f110.ini` as the base.
2. **Override** (optional): Apply any runtime changes (e.g., friction, mass) via a mapping file or CLI.
3. **Run‑time**: Write the final INI to `output/track_<id>/f110.ini` and pass it to the optimizer using `--params_path`.

**Key Roboracer values** (to customize in the INI):

```ini
[GENERAL_OPTIONS]
veh_params = {"v_max": 15.0,      # max speed (m/s)
              "mass": 3.74,       # vehicle mass (kg)
              "width": 0.296,     # vehicle width (m)
              "curvlim": 3.0}     # max curvature (rad/m)

[OPTIMIZATION_OPTIONS]
optim_opts_mintime = {"width_opt": 0.9,   # safety margin (m)
                      "mue": 0.9}         # friction coefficient (concrete)
```

**Parameter source priority:**
1. CLI arguments (highest)
2. `config/optimizer/mapping.yaml` (optional overrides)
3. `config/vehicle/f110.ini` (base defaults)

---

## 4. Calling the Optimizer

From our Python pipeline, use **subprocess** inside the Conda environment:

```python
import subprocess
from pathlib import Path

def run_raceline(track_csv: Path, map_name: str, output_csv: Path):
    cmd = [
        "conda", "run", "-n", "raceline",
        "python3",
        "vendor/raceline-optimization/main_globaltraj_f110.py",
        "--map_name", map_name,
        "--map_path", str(track_csv),
        "--export_path", str(output_csv)
    ]
    subprocess.run(cmd, check=True, cwd=Path.cwd())
```

---

## 5. Output Parsing

The optimizer exports a **Race Trajectory** CSV (7 columns):

| Column | Description |
|--------|-------------|
| `s_m` | Arc length (m) |
| `x_m` | X coordinate (m) |
| `y_m` | Y coordinate (m) |
| `psi_rad` | Heading (rad) |
| `kappa_radpm` | Curvature (rad/m) |
| `vx_mps` | Target velocity (m/s) |
| `ax_mps2` | Target acceleration (m/s²) |

**Our `track-optimized-centerline.csv`** will be columns 2–3 (`x_m, y_m`).

Optionally, we can store the full 7‑column output as `track-raceline-full.csv` for analysis.

---

## 6. File Structure (Example)

```
output/track_<id>/
├── track-centerline.csv          # x_m, y_m, w_tr_right, w_tr_left
├── track-optimized-centerline.csv # x_m, y_m  (optimized racing line)
├── track-raceline-full.csv       # full 7‑column output
├── vehicle-params.ini            # generated racecar.ini
└── metadata.yaml                 # seed, params, etc.
```