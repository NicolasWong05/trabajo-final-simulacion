import csv
from pathlib import Path

def leer_csv_numerico(ruta: Path, decimal_coma: bool=False) -> list[float]:
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró: {ruta.resolve()}")
    datos=[]
    with ruta.open('r',encoding='utf-8-sig',newline='') as archivo:
        for fila in csv.reader(archivo,delimiter=';'):
            for celda in fila:
                celda=celda.strip()
                if not celda: continue
                if decimal_coma: celda=celda.replace(',','.')
                try:
                    valor=float(celda)
                    if valor>0: datos.append(valor)
                except ValueError:
                    pass
    if not datos: raise ValueError(f"No hay datos numéricos en {ruta.name}")
    return datos
