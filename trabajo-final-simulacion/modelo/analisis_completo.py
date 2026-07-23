"""Indicadores completos, verificación, validación y comparación estadística.
Genera los insumos de las secciones 14 a 18 del informe."""
from pathlib import Path
import random, simpy, numpy as np, pandas as pd
from scipy import stats
from utilidades import leer_csv_numerico

BASE=Path(__file__).resolve().parents[1]; DATOS=BASE/'datos'; RESULTADOS=BASE/'resultados'; GRAFICOS=RESULTADOS/'graficos'
GRAFICOS.mkdir(parents=True,exist_ok=True)
DURACION=3600; REPLICAS=30; MAQUINAS_AS_IS=1
LLEGADAS=leer_csv_numerico(DATOS/'llegadas.csv'); SERVICIOS=leer_csv_numerico(DATOS/'servicios.csv',True)

def acumular(env,r):
    """Integra las áreas bajo las curvas de cola, sistema y ocupación."""
    dt=env.now-r['t_prev']
    r['area_cola']+=r['n_cola']*dt; r['area_sistema']+=r['n_sistema']*dt; r['area_ocupadas']+=r['n_ocupadas']*dt
    r['t_prev']=env.now

def usuario(env,maquinas,r,factor_servicio):
    llegada=env.now; acumular(env,r); r['n_cola']+=1; r['n_sistema']+=1
    with maquinas.request() as req:
        yield req
        acumular(env,r); r['n_cola']-=1; r['n_ocupadas']+=1
        espera=env.now-llegada; servicio=random.choice(SERVICIOS)*factor_servicio
        yield env.timeout(servicio)
        acumular(env,r); r['n_ocupadas']-=1; r['n_sistema']-=1
        r['esperas'].append(espera); r['sistema'].append(env.now-llegada); r['servicios'].append(servicio); r['atendidos']+=1

def generador(env,maquinas,r,factor_llegadas,factor_servicio):
    while True:
        entre=random.choice(LLEGADAS)*factor_llegadas
        yield env.timeout(entre)
        r['entre_llegadas'].append(entre); r['llegados']+=1
        env.process(usuario(env,maquinas,r,factor_servicio))

def ejecutar(maquinas,factor_llegadas=1,factor_servicio=1,semilla=1,duracion=DURACION):
    random.seed(semilla); env=simpy.Environment(); recurso=simpy.Resource(env,capacity=maquinas)
    r={'esperas':[],'sistema':[],'servicios':[],'entre_llegadas':[],'atendidos':0,'llegados':0,
       't_prev':0.0,'n_cola':0,'n_sistema':0,'n_ocupadas':0,'area_cola':0.0,'area_sistema':0.0,'area_ocupadas':0.0}
    env.process(generador(env,recurso,r,factor_llegadas,factor_servicio)); env.run(until=duracion)
    r['t_prev']=min(r['t_prev'],duracion); acumular(env,r)
    return {'Tiempo promedio de espera':np.mean(r['esperas']) if r['esperas'] else 0.0,
            'Tiempo promedio en el sistema':np.mean(r['sistema']) if r['sistema'] else 0.0,
            'Longitud promedio de cola':r['area_cola']/duracion,
            'Usuarios promedio en el sistema':r['area_sistema']/duracion,
            'Utilización':r['area_ocupadas']/(duracion*maquinas),
            'Usuarios atendidos':r['atendidos'],
            'Usuarios llegados':r['llegados'],
            'Throughput (usuarios/hora)':r['atendidos']*3600/duracion,
            'Servicio medio simulado':np.mean(r['servicios']) if r['servicios'] else 0.0,
            'Entre llegadas medio simulado':np.mean(r['entre_llegadas']) if r['entre_llegadas'] else 0.0}

COLUMNAS=['Tiempo promedio de espera','Tiempo promedio en el sistema','Longitud promedio de cola',
          'Usuarios promedio en el sistema','Utilización','Usuarios atendidos','Throughput (usuarios/hora)']

def intervalo(x,confianza=.95):
    x=np.array(x,float); n=len(x); media=x.mean(); s=x.std(ddof=1)
    h=stats.t.ppf(.5+confianza/2,n-1)*s/np.sqrt(n)
    return media,s,media-h,media+h,h

def resumir(df,escenario):
    fila={'Escenario':escenario}
    for c in COLUMNAS:
        m,s,li,ls,h=intervalo(df[c])
        fila[f'{c} — media']=m; fila[f'{c} — desv.']=s; fila[f'{c} — LI 95%']=li; fila[f'{c} — LS 95%']=ls; fila[f'{c} — semiamplitud']=h
    return fila

# ---------------------------------------------------------------- escenarios
ESCENARIOS={'AS-IS':(MAQUINAS_AS_IS,1,1),'Optimista':(MAQUINAS_AS_IS,1,.85),
            'Pesimista':(MAQUINAS_AS_IS,.8,1),'TO-BE':(MAQUINAS_AS_IS+1,1,1)}
detalle=[]; resumen=[]; por_escenario={}
for nombre,(m,fl,fs) in ESCENARIOS.items():
    filas=[]
    for rep in range(1,REPLICAS+1):
        r=ejecutar(m,fl,fs,rep); r['Escenario']=nombre; r['Réplica']=rep; filas.append(r); detalle.append(r)
    df=pd.DataFrame(filas); por_escenario[nombre]=df; resumen.append(resumir(df,nombre))
det=pd.DataFrame(detalle); res=pd.DataFrame(resumen)
det.to_csv(RESULTADOS/'indicadores_replicas.csv',index=False,encoding='utf-8-sig')
res.to_csv(RESULTADOS/'indicadores_resumen_ic.csv',index=False,encoding='utf-8-sig')

# ---------------------------------------------------- verificación del modelo
verif=[]
a=ejecutar(1,semilla=7); b=ejecutar(1,semilla=7)
verif.append({'Prueba':'Reproducibilidad (misma semilla 7)','Resultado':f"{a['Tiempo promedio de espera']:.4f} vs {b['Tiempo promedio de espera']:.4f}",
              'Criterio':'Idénticos','Veredicto':'CORRECTO' if abs(a['Tiempo promedio de espera']-b['Tiempo promedio de espera'])<1e-9 else 'FALLA'})
c=ejecutar(1,semilla=8)
verif.append({'Prueba':'Semillas distintas generan trayectorias distintas','Resultado':f"semilla 7={a['Tiempo promedio de espera']:.2f} s; semilla 8={c['Tiempo promedio de espera']:.2f} s",
              'Criterio':'Diferentes','Veredicto':'CORRECTO' if abs(a['Tiempo promedio de espera']-c['Tiempo promedio de espera'])>1e-6 else 'FALLA'})
d=ejecutar(50,semilla=3)
verif.append({'Prueba':'Capacidad muy alta (50 máquinas) => espera nula','Resultado':f"espera = {d['Tiempo promedio de espera']:.4f} s; cola = {d['Longitud promedio de cola']:.4f}",
              'Criterio':'≈ 0','Veredicto':'CORRECTO' if d['Tiempo promedio de espera']<1e-6 else 'FALLA'})
e=ejecutar(1,factor_llegadas=20,semilla=3)
verif.append({'Prueba':'Llegadas muy espaciadas (×20) => cola casi nula','Resultado':f"espera = {e['Tiempo promedio de espera']:.4f} s; utilización = {e['Utilización']:.3f}",
              'Criterio':'espera < 5 % del servicio medio','Veredicto':'CORRECTO' if e['Tiempo promedio de espera']<.05*np.mean(SERVICIOS) else 'FALLA'})
f=ejecutar(1,semilla=5)
lit=f['Utilización']; teor=f['Usuarios atendidos']*f['Servicio medio simulado']/3600
verif.append({'Prueba':'Coherencia utilización vs tiempo de servicio acumulado','Resultado':f"integrada = {lit:.4f}; calculada = {teor:.4f}",
              'Criterio':'Diferencia < 0,02','Veredicto':'CORRECTO' if abs(lit-teor)<.02 else 'REVISAR'})
g=ejecutar(2,semilla=5)
ls_=g['Usuarios promedio en el sistema']; little=(g['Usuarios atendidos']/3600)*g['Tiempo promedio en el sistema']
verif.append({'Prueba':'Ley de Little L = λ·W (TO-BE, semilla 5)','Resultado':f"L integrado = {ls_:.4f}; λ·W = {little:.4f}",
              'Criterio':'Diferencia relativa < 5 %','Veredicto':'CORRECTO' if abs(ls_-little)/ls_<.05 else 'REVISAR'})
ver=pd.DataFrame(verif); ver.to_csv(RESULTADOS/'verificacion.csv',index=False,encoding='utf-8-sig')

# ------------------------------------------------------ validación con datos
media_ll=np.mean(LLEGADAS); media_sv=np.mean(SERVICIOS)
sim_as=por_escenario['AS-IS']; sim_to=por_escenario['TO-BE']
det_as=det[det['Escenario']=='AS-IS']; det_to=det[det['Escenario']=='TO-BE']
lam=1/media_ll; mu=1/media_sv; rho1=lam/mu; rho2=lam/(2*mu)
# M/M/2 teórico para el TO-BE (sistema estable) y corrección Allen-Cunneen para G/G/2
p0=1/(1+2*rho2+(2*rho2)**2/(2*(1-rho2))); Lq2=p0*((2*rho2)**2*rho2)/(2*(1-rho2)**2); Wq2=Lq2/lam
ca2=(np.std(LLEGADAS,ddof=1)/media_ll)**2; cs2=(np.std(SERVICIOS,ddof=1)/media_sv)**2
Wq_ac=Wq2*(ca2+cs2)/2; Lq_ac=Wq_ac*lam
val=[{'Aspecto':'Tiempo medio entre llegadas','Observado en campo':f'{media_ll:.2f} s','Modelo de simulación':f"{det_as['Entre llegadas medio simulado'].mean():.2f} s",'Error relativo':f"{abs(det_as['Entre llegadas medio simulado'].mean()-media_ll)/media_ll*100:.2f} %"},
     {'Aspecto':'Tiempo medio de recarga','Observado en campo':f'{media_sv:.2f} s','Modelo de simulación':f"{det_as['Servicio medio simulado'].mean():.2f} s",'Error relativo':f"{abs(det_as['Servicio medio simulado'].mean()-media_sv)/media_sv*100:.2f} %"},
     {'Aspecto':'Usuarios que llegan en 1 hora','Observado en campo':f'{3600/media_ll:.1f}','Modelo de simulación':f"{det_as['Usuarios llegados'].mean():.1f}",'Error relativo':f"{abs(det_as['Usuarios llegados'].mean()-3600/media_ll)/(3600/media_ll)*100:.2f} %"},
     {'Aspecto':'Factor de utilización ρ (1 máquina)','Observado en campo':f'{rho1:.4f} (teórico)','Modelo de simulación':f"{det_as['Utilización'].mean():.4f}",'Error relativo':f"{abs(det_as['Utilización'].mean()-rho1)/rho1*100:.2f} %"},
     {'Aspecto':'Factor de utilización ρ (2 máquinas)','Observado en campo':f'{rho2:.4f} (teórico)','Modelo de simulación':f"{det_to['Utilización'].mean():.4f}",'Error relativo':f"{abs(det_to['Utilización'].mean()-rho2)/rho2*100:.2f} %"},
     {'Aspecto':'Espera en cola Wq — TO-BE vs M/M/2','Observado en campo':f'{Wq2:.2f} s (teórico)','Modelo de simulación':f"{det_to['Tiempo promedio de espera'].mean():.2f} s",'Error relativo':f"{abs(det_to['Tiempo promedio de espera'].mean()-Wq2)/Wq2*100:.2f} %"},
     {'Aspecto':'Longitud de cola Lq — TO-BE vs M/M/2','Observado en campo':f'{Lq2:.4f} (teórico)','Modelo de simulación':f"{det_to['Longitud promedio de cola'].mean():.4f}",'Error relativo':f"{abs(det_to['Longitud promedio de cola'].mean()-Lq2)/Lq2*100:.2f} %"},
     {'Aspecto':'Espera Wq — TO-BE vs Allen-Cunneen (G/G/2)','Observado en campo':f'{Wq_ac:.2f} s (aprox.)','Modelo de simulación':f"{det_to['Tiempo promedio de espera'].mean():.2f} s",'Error relativo':f"{abs(det_to['Tiempo promedio de espera'].mean()-Wq_ac)/Wq_ac*100:.2f} %"},
     {'Aspecto':'Coef. de variación Ca² / Cs² de los datos','Observado en campo':f'Ca² = {ca2:.4f}','Modelo de simulación':f'Cs² = {cs2:.4f}','Error relativo':'—'}]
pd.DataFrame(val).to_csv(RESULTADOS/'validacion.csv',index=False,encoding='utf-8-sig')

# ------------------------------------------- comparación estadística AS-IS/TO-BE
comp=[]
for c in COLUMNAS:
    x=det_as[c].to_numpy(float); y=det_to[c].to_numpy(float)
    t,p=stats.ttest_rel(x,y); dif=y-x; m,s,li,ls,h=intervalo(dif)
    comp.append({'Indicador':c,'AS-IS':x.mean(),'TO-BE':y.mean(),'Diferencia':m,
                 'Variación %':(y.mean()-x.mean())/x.mean()*100 if x.mean() else np.nan,
                 'IC 95% de la diferencia':f'[{li:.3f} ; {ls:.3f}]','t pareado':t,'p-valor':p,
                 'Significativo (α=0,05)':'Sí' if p<.05 else 'No'})
pd.DataFrame(comp).to_csv(RESULTADOS/'comparacion_as_is_to_be.csv',index=False,encoding='utf-8-sig')

# --------------------------------------- sensibilidad al número de máquinas
sens=[]
for m in range(1,5):
    filas=[ejecutar(m,semilla=rep) for rep in range(1,REPLICAS+1)]
    df=pd.DataFrame(filas)
    sens.append({'Máquinas':m,'Tiempo promedio de espera':df['Tiempo promedio de espera'].mean(),
                 'Tiempo promedio en el sistema':df['Tiempo promedio en el sistema'].mean(),
                 'Longitud promedio de cola':df['Longitud promedio de cola'].mean(),
                 'Utilización':df['Utilización'].mean(),'Usuarios atendidos':df['Usuarios atendidos'].mean()})
sen=pd.DataFrame(sens); sen.to_csv(RESULTADOS/'sensibilidad_maquinas.csv',index=False,encoding='utf-8-sig')

pd.set_option('display.width',200)
print('\n=== RESUMEN POR ESCENARIO (media e IC 95%) ===')
print(res[['Escenario']+[f'{c} — media' for c in COLUMNAS]].round(3).to_string(index=False))
print('\n=== VERIFICACIÓN ==='); print(ver.to_string(index=False))
print('\n=== VALIDACIÓN ==='); print(pd.DataFrame(val).to_string(index=False))
print('\n=== COMPARACIÓN AS-IS vs TO-BE ==='); print(pd.DataFrame(comp).round(4).to_string(index=False))
print('\n=== SENSIBILIDAD ==='); print(sen.round(3).to_string(index=False))
