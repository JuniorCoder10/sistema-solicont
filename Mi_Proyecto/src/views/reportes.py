# src/views/reportes.py
# Vista del Módulo de Reportes
# Genera reportes de recuperación de cartera, morosos,
# productividad de gestores, usando algoritmos de ordenamiento.

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from src.database import (
    obtener_clientes_morosos,
    obtener_productividad_gestores,
    obtener_recuperacion_mensual,
    obtener_deudas_por_estado,
    obtener_todos_los_compromisos,
    obtener_todas_las_deudas,
)
from src.algorithms import quicksort, mergesort
from src.data_structures import (
    generar_resumen_morosos_paralelo,
    calcular_estadisticas_deudas,
    crear_tabla_resumen_gestores,
    agrupar_resultados_por_tipo,
)
from src.database import obtener_todas_las_gestiones


def mostrar_reportes():
    """Renderiza el módulo de reportes y análisis de cobranza."""

    st.markdown("## 📊 Reportes de Cobranza")
    st.caption("Análisis de recuperación de cartera, morosidad y productividad de gestores.")

    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Recuperación de Cartera",
        "🔴 Clientes Morosos",
        "👥 Productividad Gestores",
        "📉 Análisis de Resultados",
    ])

    with tab1:
        _reporte_recuperacion()

    with tab2:
        _reporte_morosos()

    with tab3:
        _reporte_productividad()

    with tab4:
        _reporte_resultados_gestion()


def _reporte_recuperacion():
    """Reporte de recuperación mensual y por estado de deudas."""

    st.subheader("📈 Recuperación de Cartera Mensual")

    # Gráfico de recuperación mensual
    datos_mes = obtener_recuperacion_mensual()

    if datos_mes:
        df_mes = pd.DataFrame(
            [(dict(f)['mes'], dict(f)['total_recuperado']) for f in datos_mes],
            columns=['Mes', 'Recuperado (S/)']
        )
        fig = px.bar(
            df_mes, x='Mes', y='Recuperado (S/)',
            color_discrete_sequence=['#6366f1'],
            template='plotly_dark',
            title='Monto Recuperado por Mes',
            text='Recuperado (S/)',
        )
        fig.update_traces(texttemplate='S/ %{text:,.0f}', textposition='outside')
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#cbd5e1',
            height=350,
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Aún no hay pagos registrados.")

    st.divider()

    # Estadísticas de deudas usando arreglos paralelos y algoritmos académicos
    st.subheader("📊 Estadísticas de Deudas (Algoritmos Académicos)")
    st.caption("Los montos a continuación son calculados mediante funciones manuales de estadística (sin librerías externas).")

    todas_deudas = obtener_todas_las_deudas()
    if todas_deudas:
        # Convertir a lista de diccionarios para los algoritmos
        lista_deudas = [dict(d) for d in todas_deudas]

        # Extraer el arreglo de montos pendientes (arreglo paralelo de un campo)
        montos = [d['monto_pendiente'] for d in lista_deudas]

        # Usar la función académica de estadísticas manuales
        stats = calcular_estadisticas_deudas(montos)

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Σ Total Pendiente", f"S/ {stats['suma']:,.2f}")
        with col2:
            st.metric("x̄ Promedio por Deuda", f"S/ {stats['promedio']:,.2f}")
        with col3:
            st.metric("↑ Deuda Máxima", f"S/ {stats['maximo']:,.2f}")
        with col4:
            st.metric("↓ Deuda Mínima", f"S/ {stats['minimo']:,.2f}")


def _reporte_morosos():
    """Reporte de clientes morosos ordenados por deuda (QuickSort)."""

    st.subheader("🔴 Ranking de Clientes Morosos")
    st.caption("Lista ordenada de mayor a menor deuda pendiente usando el **Algoritmo QuickSort**.")

    # Obtener morosos usando la función que usa arreglos paralelos
    resumen = generar_resumen_morosos_paralelo()

    if resumen['total_registros'] == 0:
        st.success("✅ ¡No hay clientes morosos registrados!")
        return

    # Mostrar métricas del resumen
    total_morosos = resumen['total_registros']
    total_monto   = sum(resumen['montos_pendientes'])

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Clientes Morosos", total_morosos)
    with col2:
        st.metric("Cartera en Mora", f"S/ {total_monto:,.2f}")

    st.info(f"""
    🔬 **Proceso Académico de Ordenamiento:**
    1. Se cargaron {total_morosos} clientes morosos en **arreglos paralelos**
       (nombres, montos, celulares, cantidad de deudas)
    2. Se aplicó **QuickSort** al arreglo de montos de mayor a menor
    3. El resultado ya aparece ordenado correctamente abajo
    """)

    # Construir DataFrame a partir de los arreglos paralelos
    df_morosos = pd.DataFrame({
        'Cliente':           resumen['nombres'],
        'Celular':           resumen['celulares'],
        'Deudas Activas':    resumen['cantidad_deudas'],
        'Total Pendiente (S/)': resumen['montos_pendientes'],
    })

    # Formatear montos
    df_morosos['Total Pendiente (S/)'] = df_morosos['Total Pendiente (S/)'].apply(
        lambda x: f"{x:,.2f}"
    )

    # Agregar columna de prioridad (top N recibe badge rojo)
    df_morosos.insert(0, '#', range(1, len(df_morosos) + 1))

    st.dataframe(df_morosos, use_container_width=True, hide_index=True)

    # Gráfico de barras horizontal de top 10 morosos
    top_10 = list(zip(resumen['nombres'][:10], resumen['montos_pendientes'][:10]))
    if top_10:
        nombres_top, montos_top = zip(*top_10)
        fig = px.bar(
            x=montos_top,
            y=nombres_top,
            orientation='h',
            color=montos_top,
            color_continuous_scale='RdYlGn_r',
            template='plotly_dark',
            labels={'x': 'Monto Pendiente (S/)', 'y': 'Cliente'},
            title='Top 10 Clientes con Mayor Deuda',
        )
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#cbd5e1',
            height=400,
            showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True)


def _reporte_productividad():
    """Reporte de productividad de gestores con tabla de tuplas."""

    st.subheader("👥 Productividad de Gestores de Cobranza")
    st.caption("Ranking de gestores basado en gestiones, promesas de pago y pagos logrados.")

    # Usar la función de estructuras de datos que retorna lista de tuplas
    tabla_gestores = crear_tabla_resumen_gestores()

    if not tabla_gestores:
        st.info("No hay datos de gestiones registradas.")
        return

    st.info(f"""
    🔬 **Proceso Académico — Estructura de Datos:**
    Los datos se almacenan en una **Lista de Tuplas** (estructura inmutable):
    `[(gestor, total_gestiones, promesas, pagos_logrados), ...]`
    Esta es una **Estructura Combinada**: lista de tuplas con datos estructurados.
    """)

    # Construir DataFrame desde la lista de tuplas
    df_gestores = pd.DataFrame(
        tabla_gestores,
        columns=['Gestor', 'Total Gestiones', 'Promesas Logradas', 'Pagos Obtenidos']
    )

    # Calcular tasa de efectividad (promesas / total gestiones)
    df_gestores['Efectividad (%)'] = df_gestores.apply(
        lambda row: f"{(row['Promesas Logradas'] / row['Total Gestiones'] * 100):.1f}%"
        if row['Total Gestiones'] > 0 else "0.0%",
        axis=1
    )

    st.dataframe(df_gestores, use_container_width=True, hide_index=True)

    # Gráfico de barras agrupadas
    if len(df_gestores) > 0:
        fig = go.Figure()
        fig.add_trace(go.Bar(
            name='Total Gestiones',
            x=df_gestores['Gestor'],
            y=df_gestores['Total Gestiones'],
            marker_color='#6366f1',
        ))
        fig.add_trace(go.Bar(
            name='Promesas Logradas',
            x=df_gestores['Gestor'],
            y=df_gestores['Promesas Logradas'],
            marker_color='#f59e0b',
        ))
        fig.add_trace(go.Bar(
            name='Pagos Obtenidos',
            x=df_gestores['Gestor'],
            y=df_gestores['Pagos Obtenidos'],
            marker_color='#10b981',
        ))
        fig.update_layout(
            barmode='group',
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#cbd5e1',
            height=350,
            title='Productividad por Gestor',
        )
        st.plotly_chart(fig, use_container_width=True)


def _reporte_resultados_gestion():
    """Análisis de resultados de gestiones (diccionario de contadores)."""

    st.subheader("📉 Análisis de Resultados de Gestiones")
    st.caption("Distribución de resultados de las gestiones de cobranza realizadas.")

    gestiones = obtener_todas_las_gestiones()
    lista_gestiones = [dict(g) for g in gestiones]

    if not lista_gestiones:
        st.info("No hay gestiones registradas.")
        return

    # Usar función académica de agrupación por diccionario de contadores
    contadores = agrupar_resultados_por_tipo(lista_gestiones)

    st.info(f"""
    🔬 **Proceso Académico — Estructura Combinada:**
    Se usa un **Diccionario de Contadores** para agrupar resultados:
    `{{'No contesta': N, 'Promesa de pago': M, ...}}`
    Implementado manualmente sin pandas groupby para fines académicos.
    """)

    # Mostrar tabla de contadores
    df_cont = pd.DataFrame(
        [(k, v) for k, v in sorted(contadores.items(), key=lambda x: x[1], reverse=True)],
        columns=['Resultado', 'Cantidad']
    )

    col1, col2 = st.columns([2, 3])

    with col1:
        st.dataframe(df_cont, use_container_width=True, hide_index=True)

    with col2:
        total = sum(contadores.values())
        df_cont['Porcentaje'] = (df_cont['Cantidad'] / total * 100).round(1)

        fig = px.pie(
            df_cont,
            names='Resultado',
            values='Cantidad',
            template='plotly_dark',
            hole=0.4,
            title='Distribución de Resultados',
            color_discrete_sequence=px.colors.qualitative.Set3,
        )
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            font_color='#cbd5e1',
            height=350,
        )
        st.plotly_chart(fig, use_container_width=True)

    # Mostrar compromisos pendientes de vencer
    st.divider()
    st.subheader("⏰ Compromisos por Vencer")

    compromisos = obtener_todos_los_compromisos()
    pendientes  = [dict(c) for c in compromisos if c['estado'] == 'Pendiente']

    if pendientes:
        # Ordenar por fecha prometida usando MergeSort académico
        pendientes_ord = mergesort(pendientes, 'fecha_prometida', ascendente=True)

        df_comp = pd.DataFrame(pendientes_ord[:15])  # Mostrar los 15 más próximos
        cols = {
            'fecha_prometida': 'Fecha Prometida',
            'cliente_nombre': 'Cliente',
            'celular': 'Celular',
            'monto_prometido': 'Monto (S/)',
            'estado': 'Estado',
        }
        df_vis = df_comp[[c for c in cols if c in df_comp.columns]].rename(columns=cols)
        df_vis['Monto (S/)'] = df_vis['Monto (S/)'].apply(lambda x: f"{x:,.2f}")
        st.dataframe(df_vis, use_container_width=True, hide_index=True)
    else:
        st.success("No hay compromisos pendientes por vencer.")
