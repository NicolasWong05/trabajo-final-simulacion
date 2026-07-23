from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from utilidades import leer_csv_numerico

BASE=Path(__file__).resolve().parents[1]
DATOS=BASE/'datos'; RESULTADOS=BASE/'resultados'; GRAFICOS=RESULTADOS/'graficos'
GRAFICOS.mkdir(parents=True,exist_ok=True)

llegadas=leer_csv_numerico(DATOS/'llegadas.csv')
servicios=leer_csv_numerico(DATOS/'servicios.csv',decimal_coma=True)

def resumen(x):
    x=np.array(x,float)
    return {'Cantidad':len(x),'Media':x.mean(),'Mediana':np.median(x),'Mínimo':x.min(),'Máximo':x.max(),'Desviación estándar':x.std(ddof=1),'Varianza':x.var(ddof=1),'Percentil 25':np.percentile(x,25),'Percentil 75':np.percentile(x,75),'Asimetría':stats.skew(x,bias=False)}

def histograma(x,titulo,archivo):
    x=np.array(x,float)
    plt.figure(figsize=(9,5.5)); plt.hist(x,bins=np.histogram_bin_edges(x,bins='fd'),edgecolor='black',alpha=.75)
    plt.axvline(x.mean(),linestyle='--',label=f'Media = {x.mean():.2f} s'); plt.axvline(np.median(x),linestyle=':',label=f'Mediana = {np.median(x):.2f} s')
    plt.title(titulo); plt.xlabel('Tiempo (segundos)'); plt.ylabel('Frecuencia'); plt.legend(); plt.tight_layout(); plt.savefig(GRAFICOS/archivo,dpi=220); plt.close()

def boxplot(x,titulo,archivo):
    plt.figure(figsize=(8.5,4.5)); plt.boxplot(x,orientation='horizontal',showmeans=True); plt.title(titulo); plt.xlabel('Tiempo (segundos)'); plt.yticks([1],['Datos observados']); plt.tight_layout(); plt.savefig(GRAFICOS/archivo,dpi=220); plt.close()

def qq(x,titulo,archivo):
    x=np.array(x,float); params=stats.gamma.fit(x,floc=0); n=len(x)
    teoricos=stats.gamma.ppf((np.arange(1,n+1)-.5)/n,*params); observados=np.sort(x)
    plt.figure(figsize=(7,7)); plt.scatter(teoricos,observados,s=14,alpha=.6,edgecolor='black',linewidth=.3)
    lim=[0,max(teoricos.max(),observados.max())*1.02]; plt.plot(lim,lim,linestyle='--',color='red',label='Línea de referencia y = x')
    plt.title(titulo); plt.xlabel('Cuantiles teóricos Gamma (segundos)'); plt.ylabel('Cuantiles observados (segundos)')
    plt.legend(); plt.tight_layout(); plt.savefig(GRAFICOS/archivo,dpi=220); plt.close()

def comparar(x,variable):
    x=np.array(x,float); distribuciones={'Normal':stats.norm,'Exponencial':stats.expon,'Gamma':stats.gamma,'Lognormal':stats.lognorm,'Weibull':stats.weibull_min}; filas=[]
    for nombre,dist in distribuciones.items():
        params=dist.fit(x,floc=0) if nombre!='Normal' else dist.fit(x)
        ll=np.sum(dist.logpdf(x,*params)); k=len(params); aic=2*k-2*ll; bic=k*np.log(len(x))-2*ll; ks,p=stats.kstest(x,dist.cdf,args=params)
        filas.append({'Variable':variable,'Distribución':nombre,'AIC':aic,'BIC':bic,'KS':ks,'p-valor':p})
    return pd.DataFrame(filas).sort_values('AIC')

tabla=pd.DataFrame({'Estadístico':list(resumen(llegadas).keys()),'Tiempo entre llegadas':list(resumen(llegadas).values()),'Tiempo de recarga':list(resumen(servicios).values())})
tabla.to_csv(RESULTADOS/'estadisticos_descriptivos.csv',index=False,encoding='utf-8-sig')
histograma(llegadas,'Histograma del tiempo entre llegadas','histograma_llegadas.png')
histograma(servicios,'Histograma del tiempo de recarga','histograma_recargas.png')
boxplot(llegadas,'Boxplot del tiempo entre llegadas','boxplot_llegadas.png')
boxplot(servicios,'Boxplot del tiempo de recarga','boxplot_recargas.png')
qq(llegadas,'Gráfico Q-Q del tiempo entre llegadas (Gamma)','qq_llegadas.png')
qq(servicios,'Gráfico Q-Q del tiempo de recarga (Gamma)','qq_recargas.png')
pd.concat([comparar(llegadas,'Tiempo entre llegadas'),comparar(servicios,'Tiempo de recarga')]).to_csv(RESULTADOS/'comparacion_distribuciones.csv',index=False,encoding='utf-8-sig')
print(tabla.round(2).to_string(index=False))
