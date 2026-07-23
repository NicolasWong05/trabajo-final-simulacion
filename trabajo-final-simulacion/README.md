# Simulación del proceso de recarga del Metropolitano

Proyecto del curso **Simulación de Sistemas**. Utiliza datos de tiempos entre llegadas y tiempos de recarga para comparar los escenarios AS-IS, Optimista, Pesimista y TO-BE.

## Instalación

```bash
pip install -r requirements.txt
```

## Ejecución

```bash
python modelo/analisis_estadistico.py
python modelo/simulacion_as_is.py
python modelo/simulacion_to_be.py
python modelo/ejecutar_escenarios.py
python modelo/analisis_completo.py
python modelo/generar_graficos_resultados.py
```

El orden importa: `generar_graficos_resultados.py` debe ejecutarse al final,
porque consume los archivos que producen los scripts anteriores.

| Script | Qué genera |
| --- | --- |
| `analisis_estadistico.py` | Estadísticos descriptivos, histogramas, boxplots, gráficos Q-Q y comparación de distribuciones de las variables de entrada |
| `simulacion_as_is.py` | Resultados del escenario actual (1 máquina) |
| `simulacion_to_be.py` | Resultados de la propuesta de mejora (2 máquinas) |
| `ejecutar_escenarios.py` | Tabla resumen de los cuatro escenarios What-If |
| `analisis_completo.py` | Longitud de cola, utilización, throughput, intervalos de confianza al 95 %, pruebas de verificación, validación frente a M/M/2 y Allen-Cunneen, prueba t pareada AS-IS vs TO-BE y sensibilidad al número de máquinas |
| `generar_graficos_resultados.py` | Todos los gráficos comparativos de resultados |

## Parámetro principal

Los códigos usan `MAQUINAS_AS_IS = 1`, valor empleado para obtener los resultados del informe. Si se confirma otra cantidad de máquinas operativas, cambie ese valor.

## Estructura

```text
trabajo-final-simulacion/
├── README.md
├── requirements.txt
├── datos/
│   ├── llegadas.csv
│   └── servicios.csv
├── modelo/
│   ├── utilidades.py
│   ├── analisis_estadistico.py
│   ├── simulacion_as_is.py
│   ├── simulacion_to_be.py
│   ├── ejecutar_escenarios.py
│   ├── generar_graficos_resultados.py
│   └── notebook_resultados.ipynb
├── diagramas/
├── resultados/
│   └── graficos/
├── informe/
└── presentacion/
```
