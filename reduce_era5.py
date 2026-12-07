"""
reduce_era5.py — shrink hourly ERA5 GRIB files to small daily NetCDF files.

What it does (for every GRIB file given):
  1. reads the file message by message (one field at a time -> very little RAM, works on 100+ GB files)
  2. averages each field onto a coarser grid (default: 8x8 blocks -> 0.25° becomes 2°, like ModE-RA)
  3. builds DAILY values:
       - msl (sea level pressure) and t2m: daily mean of the 24 hourly values
       - tp (total precipitation):        daily total (sum of the 24 hourly accumulations)
  4. writes one NetCDF per input file, e.g. era5_t2m_jan.grib -> era5_t2m_jan_daily_2deg.nc

Units in the output:  msl -> hPa,  t2m -> K,  tp -> mm/day

Requirements (conda):
    conda install -c conda-forge python-eccodes numpy xarray netcdf4

Usage:
    python reduce_era5.py  file1.grib file2.grib ...            # output next to the input files
    python reduce_era5.py  /path/to/folder/*.grib  --out /path/to/output_folder
    python reduce_era5.py  file.grib --factor 4                 # 0.25° -> 1° instead of 2°
"""
import argparse
import datetime as dt
from pathlib import Path

import numpy as np
import xarray as xr
import eccodes as ec

ACCUMULATED = {'tp'}                       # variables summed over the day (others are averaged)
CONVERT = {'msl': (0.01, 'hPa'), 't2m': (1.0, 'K'), '2t': (1.0, 'K'), 'tp': (1000.0, 'mm/day')}
RENAME = {'2t': 't2m'}


def block_mean(field, f):
    """Average non-overlapping f x f blocks (edges that do not fill a whole block are dropped)."""
    ny, nx = (field.shape[0] // f) * f, (field.shape[1] // f) * f
    return field[:ny, :nx].reshape(ny // f, f, nx // f, f).mean(axis=(1, 3))


def grid_coords(gid, f):
    ni, nj = ec.codes_get(gid, 'Ni'), ec.codes_get(gid, 'Nj')
    lat0, lat1 = ec.codes_get(gid, 'latitudeOfFirstGridPointInDegrees'), ec.codes_get(gid, 'latitudeOfLastGridPointInDegrees')
    lon0, lon1 = ec.codes_get(gid, 'longitudeOfFirstGridPointInDegrees'), ec.codes_get(gid, 'longitudeOfLastGridPointInDegrees')
    lat = np.linspace(lat0, lat1, nj)
    lon = np.linspace(lon0, lon1 if lon1 >= lon0 else lon1 + 360, ni)
    coarse1d = lambda x: x[:(len(x) // f) * f].reshape(-1, f).mean(axis=1)
    lat_c, lon_c = coarse1d(lat), coarse1d(lon)
    lon_c = np.where(lon_c > 180, lon_c - 360, lon_c)            # -180..180 like ModE-RA
    return nj, ni, lat_c, lon_c


def reduce_file(path, out_dir, f):
    sums, counts = {}, {}
    meta = None
    with open(path, 'rb') as fh:
        n = 0
        while True:
            gid = ec.codes_grib_new_from_file(fh)
            if gid is None:
                break
            try:
                name = ec.codes_get(gid, 'shortName')
                if meta is None:
                    nj, ni, lat_c, lon_c = grid_coords(gid, f)
                    meta = dict(nj=nj, ni=ni, lat=lat_c, lon=lon_c)
                vd, vt = ec.codes_get(gid, 'validityDate'), ec.codes_get(gid, 'validityTime')
                valid = dt.datetime.strptime(f'{vd}{vt:04d}', '%Y%m%d%H%M')
                # an accumulation valid at 00:00 belongs to the previous day
                day = (valid - dt.timedelta(hours=1)).date() if name in ACCUMULATED else valid.date()
                vals = ec.codes_get_values(gid).reshape(meta['nj'], meta['ni'])
                vals = block_mean(vals, f) if f > 1 else vals
                key = (name, day)
                if key in sums:
                    sums[key] += vals; counts[key] += 1
                else:
                    sums[key] = vals.astype('float64'); counts[key] = 1
            finally:
                ec.codes_release(gid)
            n += 1
            if n % 2000 == 0:
                print(f'  {path.name}: {n} fields read …', flush=True)

    out = {}
    for name in sorted({k[0] for k in sums}):
        days = sorted(d for (v, d) in sums if v == name)
        keep, data = [], []
        for d in days:
            c = counts[(name, d)]
            if c < 20:                       # incomplete day at the edge of the file -> skip
                continue
            daily = sums[(name, d)] * (24 / c) if name in ACCUMULATED else sums[(name, d)] / c
            keep.append(np.datetime64(d)); data.append(daily)
        scale, units = CONVERT.get(name, (1.0, ''))
        vname = RENAME.get(name, name)
        out[vname] = xr.DataArray((np.array(data) * scale).astype('float32'),
                                  coords={'time': keep, 'latitude': meta['lat'], 'longitude': meta['lon']},
                                  dims=('time', 'latitude', 'longitude'), attrs={'units': units})
        print(f'  {vname}: {len(keep)} days kept, {len(days) - len(keep)} incomplete days skipped')

    ds = xr.Dataset(out).sortby('longitude')
    ds.attrs['history'] = f'daily values from hourly ERA5 ({path.name}), {f}x{f} block mean, reduce_era5.py'
    res = abs(float(ds.latitude[1] - ds.latitude[0])) if ds.sizes['latitude'] > 1 else 0
    out_path = out_dir / f'{path.stem}_daily_{res:g}deg.nc'
    ds.to_netcdf(out_path, encoding={v: {'zlib': True, 'complevel': 4} for v in ds.data_vars})
    print(f'  -> {out_path}  ({out_path.stat().st_size / 1e6:.1f} MB)')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+', type=Path)
    ap.add_argument('--factor', type=int, default=8, help='block size for coarsening (8: 0.25° -> 2°)')
    ap.add_argument('--out', type=Path, default=None, help='output folder (default: next to each input file)')
    a = ap.parse_args()
    for p in a.files:
        print(f'Processing {p} …', flush=True)
        od = a.out or p.parent
        od.mkdir(parents=True, exist_ok=True)
        reduce_file(p, od, a.factor)
