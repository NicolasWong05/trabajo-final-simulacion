from pathlib import Path
import random, simpy, numpy as np, pandas as pd
from utilidades import leer_csv_numerico
BASE=Path(__file__).resolve().parents[1]; DATOS=BASE/'datos'; RESULTADOS=BASE/'resultados'
DURACION=3600; REPLICAS=30; MAQUINAS_AS_IS=1
LLEGADAS=leer_csv_numerico(DATOS/'llegadas.csv'); SERVICIOS=leer_csv_numerico(DATOS/'servicios.csv',True)

def usuario(env,maquinas,r,factor_servicio):
    llegada=env.now
    with maquinas.request() as req:
        yield req; inicio=env.now; espera=inicio-llegada; servicio=random.choice(SERVICIOS)*factor_servicio; yield env.timeout(servicio); salida=env.now
        r['esperas'].append(espera); r['sistema'].append(salida-llegada); r['atendidos']+=1

def generador(env,maquinas,r,factor_llegadas,factor_servicio):
    while True:
        yield env.timeout(random.choice(LLEGADAS)*factor_llegadas); env.process(usuario(env,maquinas,r,factor_servicio))

def ejecutar(maquinas,factor_llegadas=1,factor_servicio=1,semilla=1):
    random.seed(semilla); env=simpy.Environment(); recurso=simpy.Resource(env,capacity=maquinas); r={'esperas':[],'sistema':[],'atendidos':0}; env.process(generador(env,recurso,r,factor_llegadas,factor_servicio)); env.run(until=DURACION)
    return {'Tiempo promedio de espera':np.mean(r['esperas']),'Tiempo promedio en el sistema':np.mean(r['sistema']),'Usuarios atendidos':r['atendidos']}

ESCENARIOS={'AS-IS':(MAQUINAS_AS_IS,1,1),'Optimista':(MAQUINAS_AS_IS,1,.85),'Pesimista':(MAQUINAS_AS_IS,.8,1),'TO-BE':(MAQUINAS_AS_IS+1,1,1)}
detalle=[]; resumen=[]
for nombre,(m,fl,fs) in ESCENARIOS.items():
    filas=[]
    for rep in range(1,REPLICAS+1):
        r=ejecutar(m,fl,fs,rep); r['Escenario']=nombre; r['Réplica']=rep; filas.append(r); detalle.append(r)
    df=pd.DataFrame(filas); resumen.append({'Escenario':nombre,'Tiempo promedio de espera':df['Tiempo promedio de espera'].mean(),'Tiempo promedio en el sistema':df['Tiempo promedio en el sistema'].mean(),'Usuarios atendidos':df['Usuarios atendidos'].mean()})
pd.DataFrame(detalle).to_csv(RESULTADOS/'resultados_replicas.csv',index=False,encoding='utf-8-sig'); pd.DataFrame(resumen).to_csv(RESULTADOS/'resultados_escenarios.csv',index=False,encoding='utf-8-sig'); print(pd.DataFrame(resumen).round(2).to_string(index=False))
