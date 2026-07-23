from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
BASE=Path(__file__).resolve().parents[1]; RESULTADOS=BASE/'resultados'; GRAFICOS=RESULTADOS/'graficos'; GRAFICOS.mkdir(parents=True,exist_ok=True)
ORDEN=['AS-IS','Optimista','Pesimista','TO-BE']
datos=pd.read_csv(RESULTADOS/'resultados_escenarios.csv')

def grafico(fuente,columna,titulo,y,archivo,etiquetas=False):
    plt.figure(figsize=(8,5)); barras=plt.bar(fuente.index if etiquetas else fuente['Escenario'],fuente[columna],edgecolor='black')
    if etiquetas:
        for b,v in zip(barras,fuente[columna]): plt.text(b.get_x()+b.get_width()/2,v,f'{v:.3f}',ha='center',va='bottom')
    plt.title(titulo); plt.xlabel('Escenario'); plt.ylabel(y); plt.tight_layout(); plt.savefig(GRAFICOS/archivo,dpi=220); plt.close()

grafico(datos,'Tiempo promedio de espera','Tiempo promedio de espera por escenario','Segundos','comparacion_tiempo_espera.png')
grafico(datos,'Tiempo promedio en el sistema','Tiempo promedio en el sistema','Segundos','comparacion_tiempo_sistema.png')
grafico(datos,'Usuarios atendidos','Usuarios atendidos durante una hora','Usuarios','comparacion_usuarios_atendidos.png')

# Los siguientes gráficos requieren haber ejecutado antes analisis_completo.py
replicas=RESULTADOS/'indicadores_replicas.csv'; sensibilidad=RESULTADOS/'sensibilidad_maquinas.csv'
if replicas.exists():
    det=pd.read_csv(replicas)
    plt.figure(figsize=(9,5.5))
    plt.boxplot([det[det['Escenario']==e]['Tiempo promedio de espera'] for e in ORDEN],tick_labels=ORDEN,showmeans=True)
    plt.title('Distribución del tiempo de espera en las 30 réplicas por escenario')
    plt.ylabel('Tiempo promedio de espera (s)'); plt.xlabel('Escenario'); plt.grid(axis='y',alpha=.3)
    plt.tight_layout(); plt.savefig(GRAFICOS/'boxplot_escenarios.png',dpi=220); plt.close()
    res=det.groupby('Escenario').mean(numeric_only=True).reindex(ORDEN)
    grafico(res,'Longitud promedio de cola','Longitud promedio de cola por escenario','Usuarios en cola','comparacion_longitud_cola.png',True)
    grafico(res,'Utilización','Utilización del recurso por escenario','Utilización','comparacion_utilizacion.png',True)

if sensibilidad.exists():
    sen=pd.read_csv(sensibilidad)
    fig,ax1=plt.subplots(figsize=(8.5,5))
    ax1.bar(sen['Máquinas'],sen['Tiempo promedio de espera'],edgecolor='black',alpha=.8,label='Tiempo de espera')
    ax1.set_xlabel('Número de máquinas de recarga'); ax1.set_ylabel('Tiempo promedio de espera (s)'); ax1.set_xticks(sen['Máquinas'])
    for x,y in zip(sen['Máquinas'],sen['Tiempo promedio de espera']): ax1.text(x,y,f'{y:.1f} s',ha='center',va='bottom')
    ax2=ax1.twinx(); ax2.plot(sen['Máquinas'],sen['Utilización'],marker='o',color='red',label='Utilización')
    ax2.set_ylabel('Utilización del recurso'); ax2.set_ylim(0,1.05)
    ax1.set_title('Sensibilidad del sistema al número de máquinas de recarga')
    fig.legend(loc='upper right',bbox_to_anchor=(.88,.85)); plt.tight_layout(); plt.savefig(GRAFICOS/'sensibilidad_maquinas.png',dpi=220); plt.close()

print('Gráficos generados correctamente en',GRAFICOS)
