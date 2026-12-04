# Aleutian - Icelandic seesaw: a window of opportunity for the Northern Hemisphere?

Climatology III – poster project (HS26, University of Bern)

Authors: Jordi Fornés Mengual and Simone Pellegrini

Notebook: `AL_IL_seesaw.ipynb`

## Overview

In winter, two large low-pressure centres dominate the Northern Hemisphere: the
Aleutian Low (AL) over the North Pacific and the Icelandic Low (IL) over the North
Atlantic. In some periods they vary in opposite directions: a weak AL goes with a
strong IL (AIS+), and vice versa (AIS−). This is the Aleutian–Icelandic Low seesaw
(Honda et al., 2005).

This project asks two questions:

1. **When is the seesaw active?** How does the AL–IL link change over six centuries
   (ModE-RA) and in the modern record (ERA5)?
2. **Is there a "window of opportunity"?** When the seesaw is active, does a clear
   January AL anomaly carry information about February in the Icelandic Low and in
   northern-European temperature?

## What the notebook does

| Section | Content |
|---|---|
| 0 | Schematic of the proposed mechanism (map with the AL, IL and northern-Europe boxes) |
| 1–2 | Settings, AL and IL indices from ModE-RA sea level pressure (SLP), standardised anomalies, seesaw index |
| 3 | Validation against Honda et al. (2005): February 1967–91 AL–IL scatter plot and correlation |
| 4 | Correlation maps of the February seesaw index with SLP, 2 m temperature and total precipitation (1967–91) |
| 5 | 25-winter moving AL–IL correlation, 1421–2008, and the active/inactive flag |
| 6a–6b | Daily AL, IL and northern-Europe temperature from ERA5; check that ERA5 reproduces the paper |
| 6c | Active/inactive periods recomputed from ERA5 and compared with ModE-RA |
| 6d | "Spread" figure: winters with a clear January AL anomaly followed day by day through February |

## Folder structure

```
.
├── AL_IL_seesaw.ipynb
├── ModE-RA_ensmean_slp_abs_1420-2009.nc
├── ModE-RA_ensmean_temp2_abs_1420-2009.nc
├── ModE-RA_ensmean_totprec_abs_1420-2009.nc
├── ERA5_daily/
│   ├── era5_msl_jan_daily_1deg.nc
│   ├── era5_msl_feb_daily_1deg.nc
│   ├── era5_t2m_jan_daily_1deg.nc
│   ├── era5_t2m_feb_daily_1deg.nc
│   ├── era5_tp_jan_daily_1deg.nc
│   └── era5_tp_feb_daily_1deg.nc
└── reduce_era5.py            (only needed to rebuild ERA5_daily/)
```
Note: files are not included in this GitHub repository due to limitation of uploading space.

## Data

- **ModE-RA** (Valler et al., 2024): global monthly paleo-reanalysis, 1421–2008, ensemble
  mean, T63 grid (about 1.9°). The notebook uses SLP, 2 m temperature and total precipitation.
  Files are opened with `decode_times=False`, because the time axis ("months since 1421-01-15")
  cannot be decoded by xarray. Year and month are rebuilt from the time index.
- **ERA5** (Hersbach et al., 2020): hourly single-level data at 0.25° for January and
  February 1940–2026, 0–90°N, downloaded from the Copernicus Climate Data Store (CDS) as GRIB.
  `reduce_era5.py` converts them to daily values on a 1° grid: mean mean-sea-level pressure
  in hPa, mean 2 m temperature in K, and daily total precipitation in mm/day:

  ```bash
  python reduce_era5.py era5_*.grib --out ERA5_daily --factor 4
  ```

  This step is not needed if the daily NetCDF files already exist.

## Requirements

`numpy`, `pandas`, `xarray`, `netCDF4`, `scipy`, `matplotlib`, `cartopy`, `jupyter`
(and `ipykernel`).
Only to rebuild `ERA5_daily/`: `python-eccodes`.

Example conda environment:

```bash
conda create -n ais_seesaw -c conda-forge --override-channels python=3.12 \
    numpy pandas xarray netcdf4 scipy matplotlib cartopy jupyter ipykernel
conda activate ais_seesaw
python -m ipykernel install --user --name ais_seesaw --display-name "Python (ais_seesaw)"
jupyter notebook
```

Then select the kernel **Python (ais_seesaw)** in the notebook.

## How to run

1. Put the ModE-RA files in the same folder as the notebook, and `ERA5_daily/` next to it.
2. Open `AL_IL_seesaw.ipynb` with the `ais_seesaw` kernel.
3. Run all cells from top to bottom (Kernel → Restart & Run All). The cells depend on each
   other, so they must be run in order.
4. The text in the notebook that quotes numbers was written from earlier runs. After a new run,
   check that the printed outputs match the text.

## Troubleshooting

- `AttributeError: np.unicode_ was removed in the NumPy 2.0 release` when importing xarray:
  the environment mixes an old xarray with NumPy 2. Use a fresh environment as above, or
  upgrade xarray.
- Kernel dies on import: run the imports one by one in a terminal inside the environment to find
  the library that crashes. Avoid mixing `pip` and `conda` in the same environment.
- `FileNotFoundError`: check `DATA` (ModE-RA folder) and `ERA` (`ERA5_daily`) in the settings cells.


## References

- M. Honda, S. Yamane, and H. Nakamura, "Impacts of the Aleutian–Icelandic low seesaw on
  surface climate during the twentieth century," *J. Climate*, vol. 18, pp. 2793–2802, 2005.
- V. Valler *et al.*, "ModE-RA: a global monthly paleo-reanalysis of the modern era 1421 to 2008,"
  *Sci. Data*, vol. 11, Art. no. 36, 2024, doi: 10.1038/s41597-023-02733-8.
- H. Hersbach *et al.*, "The ERA5 global reanalysis," *Q. J. R. Meteorol. Soc.*, vol. 146,
  no. 730, pp. 1999–2049, 2020, doi: 10.1002/qj.3803.

