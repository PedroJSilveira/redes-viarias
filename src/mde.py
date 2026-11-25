import numpy as np
import geopandas as gpd
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling, calculate_default_transform
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter
from shapely.geometry import box


def pontos_curvas(curvas, passo_m=5.0):
    xs, ys, zs = [], [], []
    for geom, z in zip(curvas.geometry, curvas["COTA_CURVA"]):
        partes = geom.geoms if geom.geom_type == "MultiLineString" else [geom]
        for linha in partes:
            n = max(2, int(linha.length / passo_m) + 1)
            for d in np.linspace(0, linha.length, n):
                p = linha.interpolate(d)
                xs.append(p.x)
                ys.append(p.y)
                zs.append(z)
    return np.array(xs), np.array(ys), np.array(zs)


def raster_de_curvas(shp, bbox_m, crs_m, saida_tif, resolucao_m=5, suavizacao=3, crs_saida=4326):
    curvas = gpd.read_file(shp)
    janela = box(*bbox_m)
    curvas = curvas[curvas.intersects(janela.buffer(200))].copy()
    curvas["geometry"] = curvas.intersection(janela.buffer(200))
    curvas = curvas[~curvas.is_empty]
    x, y, z = pontos_curvas(curvas)
    interp = LinearNDInterpolator(np.c_[x, y], z)
    x0, y0, x1, y1 = bbox_m
    cols = np.arange(x0, x1, resolucao_m) + resolucao_m / 2
    lins = np.arange(y1, y0, -resolucao_m) - resolucao_m / 2
    gx, gy = np.meshgrid(cols, lins)
    grade = interp(gx, gy)
    mask = np.isnan(grade)
    from scipy.interpolate import NearestNDInterpolator
    grade[mask] = NearestNDInterpolator(np.c_[x, y], z)(gx[mask], gy[mask])
    grade = gaussian_filter(grade, sigma=suavizacao)
    transf = from_origin(x0, y1, resolucao_m, resolucao_m)
    perfil = dict(driver="GTiff", height=grade.shape[0], width=grade.shape[1], count=1,
                  dtype="float32", crs=f"EPSG:{crs_m}", transform=transf, nodata=-9999)
    tmp = saida_tif.replace(".tif", "_utm.tif")
    with rasterio.open(tmp, "w", **perfil) as dst:
        dst.write(grade.astype("float32"), 1)
    with rasterio.open(tmp) as src:
        t, w, h = calculate_default_transform(src.crs, f"EPSG:{crs_saida}", src.width, src.height, *src.bounds)
        perfil2 = src.meta.copy()
        perfil2.update(crs=f"EPSG:{crs_saida}", transform=t, width=w, height=h)
        with rasterio.open(saida_tif, "w", **perfil2) as dst:
            reproject(rasterio.band(src, 1), rasterio.band(dst, 1), src_transform=src.transform,
                      src_crs=src.crs, dst_transform=t, dst_crs=f"EPSG:{crs_saida}",
                      resampling=Resampling.bilinear)
    return grade
