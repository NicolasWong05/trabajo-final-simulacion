from pathlib import Path
import random, simpy, numpy as np, pandas as pd
from utilidades import leer_csv_numerico
BASE=Path(__file__).resolve().parents[1]; DATOS=BASE/'datos'; RESULTADOS=BASE/'resultados'
DURACION=3600; REPLICAS=30; MAQUINAS_AS_IS=1; MAQUINAS_TO_BE=MAQUINAS_AS_IS+1
LLEGADAS=leer_csv_numerico(DATOS/'llegadas.csv'); SERVICIOS=leer_csv_numerico(DATOS/'servicios.csv',True)

def usuario(env,maquinas,r):
    llegada=env.now
    with maquinas.request() as req:
        yield req; inicio=env.now; espera=inicio-llegada; servicio=random.choice(SERVICIOS); yield env.timeout(servicio); salida=env.now
        r['esperas'].append(espera); r['sistema'].append(salida-llegada); r['atendidos']+=1

def generador(env,maquinas,r):
    while True:
        yield env.timeout(random.choice(LLEGADAS)); env.process(usuario(env,maquinas,r))

def replica(semilla):
    random.seed(semilla); env=simpy.Environment(); maquinas=simpy.Resource(env,capacity=MAQUINAS_TO_BE); r={'esperas':[],'sistema':[],'atendidos':0}; env.process(generador(env,maquinas,r)); env.run(until=DURACION)
    return {'Tiempo promedio de espera':np.mean(r['esperas']),'Tiempo promedio en el sistema':np.mean(r['sistema']),'Usuarios atendidos':r['atendidos']}

filas=[replica(i) for i in range(1,REPLICAS+1)]; df=pd.DataFrame(filas); resumen=pd.DataFrame([{'Escenario':'TO-BE','Tiempo promedio de espera':df['Tiempo promedio de espera'].mean(),'Tiempo promedio en el sistema':df['Tiempo promedio en el sistema'].mean(),'Usuarios atendidos':df['Usuarios atendidos'].mean()}]); df.to_csv(RESULTADOS/'resultados_to_be_detalle.csv',index=False,encoding='utf-8-sig'); resumen.to_csv(RESULTADOS/'resultados_to_be.csv',index=False,encoding='utf-8-sig'); print(resumen.round(2).to_string(index=False))
