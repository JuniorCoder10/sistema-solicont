# src/views/reportes.py
# Vista del Módulo de Reportes
# Genera reportes de recuperación de cartera, morosos,
# productividad de gestores, usando algoritmos de ordenamiento.

import io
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
    obtener_todos_los_pagos,
    obtener_todos_los_clientes,
    obtener_cliente_por_id,
    obtener_deudas_por_cliente,
    obtener_pagos_por_cliente,
    obtener_gestiones_por_cliente,
    obtener_compromisos_por_cliente,
    obtener_todas_las_gestiones,
    registrar_log_actividad,
)
from src.auth import obtener_usuario_actual
from src.algorithms import quicksort, mergesort
from src.data_structures import (
    generar_resumen_morosos_paralelo,
    calcular_estadisticas_deudas,
    crear_tabla_resumen_gestores,
    agrupar_resultados_por_tipo,
)


def obtener_excel_download_link(df):
    """Genera bytes de Excel para descarga en Streamlit."""
    val = io.BytesIO()
    with pd.ExcelWriter(val, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Reporte')
    return val.getvalue()


def obtener_csv_download_link(df):
    """Genera bytes de CSV para descarga en Streamlit."""
    return df.to_csv(index=False, encoding='utf-8-sig').encode('utf-8-sig')


def mostrar_opciones_descarga(df, filename_prefix="reporte"):
    """Renderiza botones de descarga para CSV y Excel en columnas estilizadas."""
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        st.download_button(
            label="📥 Descargar CSV",
            data=obtener_csv_download_link(df),
            file_name=f"{filename_prefix}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with col_d2:
        try:
            excel_data = obtener_excel_download_link(df)
            st.download_button(
                label="📥 Descargar Excel",
                data=excel_data,
                file_name=f"{filename_prefix}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
        except Exception as e:
            st.error(f"Error al preparar el archivo Excel: {e}")



def mostrar_reportes():
    """Renderiza el módulo de reportes y análisis de cobranza."""

    st.markdown("## 📊 Reportes de Cobranza")
    st.caption("Análisis de recuperación de cartera, morosidad y productividad de gestores.")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Recuperación de Cartera",
        "🔴 Clientes Morosos",
        "👥 Productividad Gestores",
        "📉 Análisis de Resultados",
        "👤 Reporte por Cliente",
    ])

    with tab1:
        _reporte_recuperacion()

    with tab2:
        _reporte_morosos()

    with tab3:
        _reporte_productividad()

    with tab4:
        _reporte_resultados_gestion()

    with tab5:
        _reporte_por_cliente()


def _reporte_recuperacion():
    """Reporte de recuperación mensual y por estado de deudas."""

    # Cargar datos para calcular porcentajes de recuperación
    todas_deudas = obtener_todas_las_deudas()
    todos_pagos = obtener_todos_los_pagos()

    monto_pendiente = sum(d['monto_pendiente'] for d in todas_deudas)
    monto_recuperado = sum(p['monto'] for p in todos_pagos)
    total_cartera = monto_pendiente + monto_recuperado

    if total_cartera > 0:
        tasa_recuperacion = (monto_recuperado / total_cartera) * 100
        tasa_pendiente = (monto_pendiente / total_cartera) * 100
    else:
        tasa_recuperacion = 0.0
        tasa_pendiente = 0.0

    st.subheader("📊 Avance General de Recuperación")
    
    col_k1, col_k2, col_k3, col_k4 = st.columns(4)
    with col_k1:
        st.metric("Total Cartera", f"S/ {total_cartera:,.2f}", help="Total cobrado + total pendiente")
    with col_k2:
        st.metric("Total Recuperado", f"S/ {monto_recuperado:,.2f}", help="Monto total cobrado hasta la fecha")
    with col_k3:
        st.metric("Tasa de Recuperación", f"{tasa_recuperacion:.2f}%", help="Porcentaje de la cartera total recuperada")
    with col_k4:
        st.metric("Tasa Pendiente (Riesgo)", f"{tasa_pendiente:.2f}%", help="Porcentaje de la cartera total pendiente de cobro")

    # Donut chart for visual representation of recovery progress
    if total_cartera > 0:
        col_donut, col_spacer = st.columns([2, 1])
        with col_donut:
            df_pie = pd.DataFrame({
                'Estado': ['Recuperado', 'Pendiente'],
                'Monto (S/)': [monto_recuperado, monto_pendiente]
            })
            fig_pie = px.pie(
                df_pie,
                names='Estado',
                values='Monto (S/)',
                hole=0.5,
                color='Estado',
                color_discrete_map={'Recuperado': '#10b981', 'Pendiente': '#f59e0b'},
                template='plotly_dark',
                title='Distribución Global de la Cartera',
            )
            fig_pie.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                font_color='#cbd5e1',
                height=260,
                margin=dict(l=0, r=0, t=30, b=0),
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    # Recovery by Creditor (Acreedor)
    st.divider()
    st.subheader("🏢 Recuperación por Empresa Acreedora")
    st.caption("Resumen agrupado en memoria de la tasa de recuperación de cartera por cada acreedor registrado.")

    credidores = {}
    for d in todas_deudas:
        dict_d = dict(d)
        cre = dict_d.get('empresa_nombre') or 'Sin Acreedor'
        if cre not in credidores:
            credidores[cre] = {'pendiente': 0.0, 'pagado': 0.0}
        credidores[cre]['pendiente'] += dict_d['monto_pendiente']
        
    for p in todos_pagos:
        dict_p = dict(p)
        cre = dict_p.get('empresa_nombre') or 'Sin Acreedor'
        if cre not in credidores:
            credidores[cre] = {'pendiente': 0.0, 'pagado': 0.0}
        credidores[cre]['pagado'] += dict_p['monto']
        
    cred_list = []
    for cre, vals in credidores.items():
        tot = vals['pendiente'] + vals['pagado']
        tasa = (vals['pagado'] / tot * 100) if tot > 0 else 0.0
        cred_list.append({
            'Acreedor': cre,
            'Total Cartera (S/)': tot,
            'Monto Pagado (S/)': vals['pagado'],
            'Monto Pendiente (S/)': vals['pendiente'],
            'Recuperación (%)': tasa
        })
        
    if cred_list:
        df_cred = pd.DataFrame(cred_list)
        df_cred_sorted = df_cred.sort_values(by='Recuperación (%)', ascending=False)
        
        # Display as chart
        fig_cred = px.bar(
            df_cred_sorted,
            x='Acreedor',
            y='Recuperación (%)',
            text='Recuperación (%)',
            color='Recuperación (%)',
            color_continuous_scale='Viridis',
            template='plotly_dark',
            title='Tasa de Recuperación por Acreedor (%)',
        )
        fig_cred.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig_cred.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#cbd5e1',
            height=300,
            coloraxis_showscale=False
        )
        st.plotly_chart(fig_cred, use_container_width=True)
        
        # Display Table
        df_cred_table = df_cred_sorted.copy()
        df_cred_table['Total Cartera (S/)'] = df_cred_table['Total Cartera (S/)'].map("S/ {:,.2f}".format)
        df_cred_table['Monto Pagado (S/)'] = df_cred_table['Monto Pagado (S/)'].map("S/ {:,.2f}".format)
        df_cred_table['Monto Pendiente (S/)'] = df_cred_table['Monto Pendiente (S/)'].map("S/ {:,.2f}".format)
        df_cred_table['Recuperación (%)'] = df_cred_table['Recuperación (%)'].map("{:.1f}%".format)
        st.dataframe(df_cred_table, use_container_width=True, hide_index=True)
        
        with st.expander("📥 Descargar Reporte de Recuperación por Acreedor"):
            mostrar_opciones_descarga(df_cred_sorted, "recuperacion_por_acreedor")
    else:
        st.info("No hay datos de deudas/pagos para agrupar por acreedor.")

    st.divider()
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
        # Opciones de descarga para la recuperación mensual
        with st.expander("📥 Descargar Datos de Recuperación Mensual"):
            mostrar_opciones_descarga(df_mes, "recuperacion_mensual")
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

        # Opciones de descarga para el listado detallado de deudas
        df_todas_deudas = pd.DataFrame(lista_deudas)
        cols_deudas = {
            'cliente_nombre': 'Cliente',
            'dni_ruc': 'DNI/RUC',
            'empresa_nombre': 'Empresa Acreedora',
            'tipo_deuda': 'Tipo de Deuda',
            'fecha_vencimiento': 'Fecha Vencimiento',
            'monto_original': 'Monto Original (S)',
            'intereses': 'Intereses (S)',
            'mora': 'Mora (S)',
            'monto_pendiente': 'Monto Pendiente (S)',
            'estado': 'Estado'
        }
        df_todas_deudas_vis = df_todas_deudas[[c for c in cols_deudas if c in df_todas_deudas.columns]].rename(columns=cols_deudas)
        st.write("")
        with st.expander("📥 Descargar Listado Detallado de Deudas (Excel/CSV)"):
            mostrar_opciones_descarga(df_todas_deudas_vis, "reporte_deudas_detalle")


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

    st.dataframe(df_morosos, use_container_width=True, hide_index=True)

    # Opciones de descarga para ranking de morosos
    df_morosos_descarga = pd.DataFrame({
        'Ranking':           range(1, len(df_morosos) + 1),
        'Cliente':           resumen['nombres'],
        'Celular':           resumen['celulares'],
        'Deudas Activas':    resumen['cantidad_deudas'],
        'Total Pendiente (S/)': resumen['montos_pendientes'],
    })
    with st.expander("📥 Descargar Ranking de Clientes Morosos"):
        mostrar_opciones_descarga(df_morosos_descarga, "ranking_clientes_morosos")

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

    # Opciones de descarga para productividad de gestores
    with st.expander("📥 Descargar Reporte de Productividad de Gestores"):
        mostrar_opciones_descarga(df_gestores, "productividad_gestores")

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

    # Opciones de descarga para resultados de gestión
    with st.expander("📥 Descargar Resultados de Gestión (Resumen)"):
        mostrar_opciones_descarga(df_cont[['Resultado', 'Cantidad']], "resultados_gestion_resumen")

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

        # Opciones de descarga para todos los compromisos pendientes de vencer
        df_comp_descarga = pd.DataFrame(pendientes_ord)
        cols_descarga = {
            'fecha_prometida': 'Fecha Prometida',
            'cliente_nombre': 'Cliente',
            'celular': 'Celular',
            'monto_prometido': 'Monto Prometido (S/)',
            'estado': 'Estado',
            'responsable': 'Responsable'
        }
        df_comp_descarga_vis = df_comp_descarga[[c for c in cols_descarga if c in df_comp_descarga.columns]].rename(columns=cols_descarga)
        st.write("")
        with st.expander("📥 Descargar Listado de Compromisos por Vencer (Excel/CSV)"):
            mostrar_opciones_descarga(df_comp_descarga_vis, "compromisos_por_vencer")
    else:
        st.success("No hay compromisos pendientes por vencer.")


def generar_pdf_estado_cuenta(cliente, deudas, pagos):
    """Genera un archivo PDF oficial y estilizado del estado de cuenta del cliente usando fpdf2."""
    from fpdf import FPDF
    import datetime
    
    class PDF(FPDF):
        def header(self):
            # Dibujar un banner superior en azul Solicont (HEX 222E56)
            self.set_fill_color(34, 46, 86)
            self.rect(0, 0, 210, 35, 'F')
            
            # Título Solicont
            self.set_text_color(255, 255, 255)
            self.set_font('helvetica', 'B', 22)
            self.set_y(8)
            self.cell(0, 8, '  SOLICONT', border=0, ln=1, align='L')
            
            self.set_font('helvetica', '', 9)
            self.cell(0, 4, '   Soluciones Financieras Contact - Estado de Cuenta Oficial', border=0, ln=1, align='L')
            self.ln(12)
            
        def footer(self):
            self.set_y(-15)
            self.set_font('helvetica', 'I', 8)
            self.set_text_color(128, 128, 128)
            self.cell(0, 10, f'Pagina {self.page_no()}/{{nb}} - Reporte generado el {datetime.datetime.now().strftime("%d/%m/%Y a las %H:%M")}', align='C')

    pdf = PDF(orientation='P', unit='mm', format='A4')
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()
    
    # Restablecer color de texto a oscuro
    pdf.set_text_color(30, 41, 59)
    pdf.ln(5)
    
    # 1. Datos del Cliente
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(0, 8, 'DATOS DEL DEUDOR', ln=1, border='B')
    pdf.ln(2)
    
    pdf.set_font('helvetica', '', 9)
    
    # Fila 1
    pdf.set_font('helvetica', 'B', 9)
    pdf.cell(30, 6, 'Cliente:', ln=0)
    pdf.set_font('helvetica', '', 9)
    pdf.cell(65, 6, f"{cliente['nombres']} {cliente['apellidos']}", ln=0)
    
    pdf.set_font('helvetica', 'B', 9)
    pdf.cell(30, 6, 'DNI / RUC:', ln=0)
    pdf.set_font('helvetica', '', 9)
    pdf.cell(65, 6, f"{cliente['dni_ruc']}", ln=1)
    
    # Fila 2
    pdf.set_font('helvetica', 'B', 9)
    pdf.cell(30, 6, 'Celular:', ln=0)
    pdf.set_font('helvetica', '', 9)
    pdf.cell(65, 6, f"{cliente['celular'] or 'No registrado'}", ln=0)
    
    pdf.set_font('helvetica', 'B', 9)
    pdf.cell(30, 6, 'Correo:', ln=0)
    pdf.set_font('helvetica', '', 9)
    pdf.cell(65, 6, f"{cliente['correo'] or 'No registrado'}", ln=1)
    
    # Fila 3
    pdf.set_font('helvetica', 'B', 9)
    pdf.cell(30, 6, 'Direccion:', ln=0)
    pdf.set_font('helvetica', '', 9)
    dir_str = f"{cliente['direccion'] or ''}, {cliente['distrito'] or ''}"
    if len(dir_str) > 40:
        dir_str = dir_str[:38] + '..'
    pdf.cell(65, 6, dir_str, ln=0)
    
    pdf.set_font('helvetica', 'B', 9)
    pdf.cell(30, 6, 'Trabajo:', ln=0)
    pdf.set_font('helvetica', '', 9)
    emp_str = f"{cliente['empresa_trabajo'] or 'No especificado'}"
    if len(emp_str) > 35:
        emp_str = emp_str[:33] + '..'
    pdf.cell(65, 6, emp_str, ln=1)
    
    pdf.ln(6)
    
    # 2. Resumen de Cuenta (KPIs)
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(0, 8, 'RESUMEN FINANCIERO DE LA CARTERA', ln=1, border='B')
    pdf.ln(3)
    
    # Calcular KPIs
    total_original = sum(d['monto_original'] + d['intereses'] + d['mora'] for d in deudas)
    total_pendiente = sum(d['monto_pendiente'] for d in deudas)
    total_pagado = sum(p['monto'] for p in pagos)
    tasa_pago = (total_pagado / total_original * 100) if total_original > 0 else 0.0
    
    # Dibujar cuadritos estilo grid
    pdf.set_fill_color(248, 250, 252) # F8FAFC
    
    pdf.set_font('helvetica', 'B', 9)
    pdf.cell(47, 8, 'Monto Asignado', border=1, fill=True, align='C', ln=0)
    pdf.cell(47, 8, 'Total Pagado', border=1, fill=True, align='C', ln=0)
    pdf.cell(47, 8, 'Saldo Pendiente', border=1, fill=True, align='C', ln=0)
    pdf.cell(47, 8, '% Regularizado', border=1, fill=True, align='C', ln=1)
    
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(47, 10, f"S/ {total_original:,.2f}", border=1, align='C', ln=0)
    pdf.cell(47, 10, f"S/ {total_pagado:,.2f}", border=1, align='C', ln=0)
    
    if total_pendiente > 0:
        pdf.set_text_color(220, 38, 38) # Rojo
    pdf.cell(47, 10, f"S/ {total_pendiente:,.2f}", border=1, align='C', ln=0)
    pdf.set_text_color(16, 185, 129) # Verde
    pdf.cell(47, 10, f"{tasa_pago:.1f}%", border=1, align='C', ln=1)
    
    pdf.set_text_color(30, 41, 59)
    pdf.ln(6)
    
    # 3. Detalle de Deudas
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(0, 8, 'DETALLE DE DEUDAS REGISTRADAS', ln=1, border='B')
    pdf.ln(3)
    
    pdf.set_fill_color(34, 46, 86) # Azul
    pdf.set_text_color(255, 255, 255) # Blanco
    pdf.set_font('helvetica', 'B', 8)
    
    pdf.cell(45, 7, 'Acreedor', border=1, fill=True, align='C', ln=0)
    pdf.cell(35, 7, 'Tipo Deuda', border=1, fill=True, align='C', ln=0)
    pdf.cell(25, 7, 'F. Vencimiento', border=1, fill=True, align='C', ln=0)
    pdf.cell(28, 7, 'Monto Original', border=1, fill=True, align='C', ln=0)
    pdf.cell(28, 7, 'Monto Pendiente', border=1, fill=True, align='C', ln=0)
    pdf.cell(29, 7, 'Estado', border=1, fill=True, align='C', ln=1)
    
    pdf.set_text_color(30, 41, 59)
    pdf.set_font('helvetica', '', 8)
    
    for d in deudas:
        acreedor = d.get('empresa_nombre') or 'Sin Acreedor'
        if len(acreedor) > 22:
            acreedor = acreedor[:20] + '..'
            
        tipo = d.get('tipo_deuda') or ''
        if len(tipo) > 18:
            tipo = tipo[:16] + '..'
            
        venc = d.get('fecha_vencimiento') or ''
        m_orig = d.get('monto_original', 0.0) + d.get('intereses', 0.0) + d.get('mora', 0.0)
        m_pend = d.get('monto_pendiente', 0.0)
        estado_d = d.get('estado') or ''
        
        pdf.cell(45, 6, f" {acreedor}", border=1, ln=0)
        pdf.cell(35, 6, f" {tipo}", border=1, ln=0)
        pdf.cell(25, 6, f"{venc}", border=1, align='C', ln=0)
        pdf.cell(28, 6, f"S/ {m_orig:,.2f}", border=1, align='R', ln=0)
        
        if m_pend > 0 and estado_d != 'Cancelada':
            pdf.set_font('helvetica', 'B', 8)
            pdf.set_text_color(220, 38, 38)
        pdf.cell(28, 6, f"S/ {m_pend:,.2f}", border=1, align='R', ln=0)
        pdf.set_text_color(30, 41, 59)
        pdf.set_font('helvetica', '', 8)
        
        pdf.cell(29, 6, f"{estado_d}", border=1, align='C', ln=1)
        
    pdf.ln(6)
    
    # 4. Historial de Pagos
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(0, 8, 'DETALLE DE PAGOS REALIZADOS', ln=1, border='B')
    pdf.ln(3)
    
    pdf.set_fill_color(34, 46, 86) # Azul
    pdf.set_text_color(255, 255, 255) # Blanco
    pdf.set_font('helvetica', 'B', 8)
    
    pdf.cell(35, 7, 'Fecha Pago', border=1, fill=True, align='C', ln=0)
    pdf.cell(40, 7, 'Deuda Aplicada', border=1, fill=True, align='C', ln=0)
    pdf.cell(40, 7, 'Metodo de Pago', border=1, fill=True, align='C', ln=0)
    pdf.cell(45, 7, 'Comprobante', border=1, fill=True, align='C', ln=0)
    pdf.cell(30, 7, 'Monto Abonado', border=1, fill=True, align='C', ln=1)
    
    pdf.set_text_color(30, 41, 59)
    pdf.set_font('helvetica', '', 8)
    
    if pagos:
        for p in pagos:
            fecha_p = p.get('fecha_pago') or ''
            tipo_d = p.get('tipo_deuda') or ''
            if len(tipo_d) > 20:
                tipo_d = tipo_d[:18] + '..'
            metodo = p.get('metodo_pago') or ''
            compr = p.get('comprobante') or ''
            if len(compr) > 22:
                compr = compr[:20] + '..'
            monto_p = p.get('monto', 0.0)
            
            pdf.cell(35, 6, f"{fecha_p}", border=1, align='C', ln=0)
            pdf.cell(40, 6, f" {tipo_d}", border=1, ln=0)
            pdf.cell(40, 6, f" {metodo}", border=1, ln=0)
            pdf.cell(45, 6, f" {compr}", border=1, ln=0)
            
            pdf.set_font('helvetica', 'B', 8)
            pdf.set_text_color(16, 185, 129) # Verde
            pdf.cell(30, 6, f"S/ {monto_p:,.2f}", border=1, align='R', ln=1)
            pdf.set_text_color(30, 41, 59)
            pdf.set_font('helvetica', '', 8)
    else:
        pdf.set_font('helvetica', 'I', 9)
        pdf.cell(0, 8, 'No se registran pagos realizados a la fecha.', border=1, align='C', ln=1)
        
    pdf.ln(8)
    
    pdf.set_font('helvetica', 'I', 7)
    pdf.set_text_color(100, 116, 139)
    pdf.multi_cell(0, 4, 'Este documento constituye una representacion oficial del estado de cuenta de la deuda del cliente registrada en el sistema Solicont. No es un titulo valor ni tiene caracter transaccional externo sin la firma autorizada del supervisor general de cobro.')
    
    return bytes(pdf.output())


def generar_excel_estado_cuenta(cliente, deudas, pagos):
    """Genera un archivo Excel formateado profesionalmente para el estado de cuenta del cliente."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    import io

    wb = Workbook()
    ws = wb.active
    ws.title = "Estado de Cuenta"
    ws.views.sheetView[0].showGridLines = True

    # Paleta corporativa (Azul Oscuro de Solicont)
    COLOR_PRIMARY = "222E56"
    COLOR_SECONDARY = "F8FAFC"
    COLOR_SUCCESS = "10B981"
    COLOR_DANGER = "EF4444"

    # Fuentes
    font_title = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    font_section = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    font_header = Font(name="Arial", size=9, bold=True, color=COLOR_PRIMARY)
    font_body = Font(name="Arial", size=9)
    font_bold = Font(name="Arial", size=9, bold=True)
    
    # Rellenos
    fill_title = PatternFill(start_color=COLOR_PRIMARY, end_color=COLOR_PRIMARY, fill_type="solid")
    fill_section = PatternFill(start_color=COLOR_PRIMARY, end_color=COLOR_PRIMARY, fill_type="solid")
    fill_header = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
    fill_kpi = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")

    # Bordes
    border_thin = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )

    # 1. Título
    ws.merge_cells("A1:H1")
    ws["A1"] = "SOLICONT — ESTADO DE CUENTA OFICIAL"
    ws["A1"].font = font_title
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws["A1"].fill = fill_title
    ws.row_dimensions[1].height = 35

    # 2. Datos del Cliente
    ws.merge_cells("A3:H3")
    ws["A3"] = "DATOS DEL CLIENTE / DEUDOR"
    ws["A3"].font = font_section
    ws["A3"].fill = fill_section
    ws["A3"].alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[3].height = 22

    client_fields = [
        ("A4", "Nombre Completo:", "B4", f"{cliente['nombres']} {cliente['apellidos']}"),
        ("E4", "DNI / RUC:", "F4", cliente['dni_ruc']),
        ("A5", "Celular:", "B5", cliente['celular'] or 'No registrado'),
        ("E5", "Correo:", "F5", cliente['correo'] or 'No registrado'),
        ("A6", "Dirección:", "B6", f"{cliente['direccion'] or ''}, {cliente['distrito'] or ''} - {cliente['departamento'] or ''}"),
        ("E6", "Trabajo:", "F6", cliente['empresa_trabajo'] or 'No especificado'),
        ("A7", "Estado Cliente:", "B7", cliente['estado']),
    ]

    for label_cell, label, val_cell, val in client_fields:
        ws[label_cell] = label
        ws[label_cell].font = font_bold
        
        # Combinar columnas para dar espacio
        if label_cell in ["A4", "A5", "A6", "A7"]:
            ws.merge_cells(f"{val_cell}:{chr(ord(val_cell[0])+1)}{val_cell[1]}")
        else:
            ws.merge_cells(f"{val_cell}:{chr(ord(val_cell[0])+2)}{val_cell[1]}")
            
        ws[val_cell] = val
        ws[val_cell].font = font_body

    ws.row_dimensions[4].height = 18
    ws.row_dimensions[5].height = 18
    ws.row_dimensions[6].height = 18
    ws.row_dimensions[7].height = 18

    # 3. Resumen de Cuenta
    ws.merge_cells("A9:H9")
    ws["A9"] = "RESUMEN FINANCIERO"
    ws["A9"].font = font_section
    ws["A9"].fill = fill_section
    ws["A9"].alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[9].height = 22

    total_original = sum(d['monto_original'] + d['intereses'] + d['mora'] for d in deudas)
    total_pendiente = sum(d['monto_pendiente'] for d in deudas)
    total_pagado = sum(p['monto'] for p in pagos)
    tasa_pago = (total_pagado / total_original) if total_original > 0 else 0.0

    kpis = [
        ("A10", "Deuda Asignada", "B10", total_original, '"S/" #,##0.00'),
        ("C10", "Total Pagado", "D10", total_pagado, '"S/" #,##0.00'),
        ("E10", "Saldo Pendiente", "F10", total_pendiente, '"S/" #,##0.00'),
        ("G10", "% Regularizado", "H10", tasa_pago, '0.0%'),
    ]

    for lbl_c, lbl, val_c, val, num_format in kpis:
        ws[lbl_c] = lbl
        ws[lbl_c].font = font_header
        ws[lbl_c].fill = fill_header
        ws[lbl_c].alignment = Alignment(horizontal="center", vertical="center")
        
        ws[val_c] = val
        ws[val_c].font = font_bold
        ws[val_c].fill = fill_kpi
        ws[val_c].alignment = Alignment(horizontal="center", vertical="center")
        ws[val_c].number_format = num_format
        ws[val_c].border = border_thin

    ws.row_dimensions[10].height = 22

    # 4. Detalle de Deudas
    ws.merge_cells("A12:H12")
    ws["A12"] = "DETALLE DE DEUDAS REGISTRADAS (ORDENADAS POR MONTO PENDIENTE)"
    ws["A12"].font = font_section
    ws["A12"].fill = fill_section
    ws["A12"].alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[12].height = 22

    headers_d = ["Acreedor", "Tipo Deuda", "Vencimiento", "Monto Original", "Intereses", "Mora", "Saldo Pendiente", "Estado"]
    for col_num, h in enumerate(headers_d, 1):
        cell = ws.cell(row=13, column=col_num)
        cell.value = h
        cell.font = font_bold
        cell.fill = fill_header
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_thin
    ws.row_dimensions[13].height = 20

    current_row = 14
    for d in deudas:
        row_values = [
            d.get('empresa_nombre') or 'Sin Acreedor',
            d.get('tipo_deuda') or '',
            d.get('fecha_vencimiento') or '',
            d.get('monto_original') or 0.0,
            d.get('intereses') or 0.0,
            d.get('mora') or 0.0,
            d.get('monto_pendiente') or 0.0,
            d.get('estado') or ''
        ]
        
        for col_num, val in enumerate(row_values, 1):
            cell = ws.cell(row=current_row, column=col_num)
            cell.value = val
            cell.font = font_body
            cell.border = border_thin
            
            # Formatos de moneda
            if col_num in [4, 5, 6, 7]:
                cell.number_format = '"S/" #,##0.00'
                cell.alignment = Alignment(horizontal="right")
            elif col_num == 3:
                cell.alignment = Alignment(horizontal="center")
                
            # Destacar saldo pendiente
            if col_num == 7:
                cell.font = Font(name="Arial", size=9, bold=True, color=COLOR_DANGER if val > 0 else COLOR_SUCCESS)
                
        ws.row_dimensions[current_row].height = 18
        current_row += 1

    current_row += 1  # Fila en blanco

    # 5. Detalle de Pagos
    ws.merge_cells(f"A{current_row}:H{current_row}")
    ws[f"A{current_row}"] = "DETALLE DE PAGOS REALIZADOS"
    ws[f"A{current_row}"].font = font_section
    ws[f"A{current_row}"].fill = fill_section
    ws[f"A{current_row}"].alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[current_row].height = 22
    
    current_row += 1
    headers_p = ["Fecha Pago", "Deuda Aplicada", "Método de Pago", "Comprobante", "Monto Abonado"]
    for col_num in range(1, 6):
        cell = ws.cell(row=current_row, column=col_num)
        cell.value = headers_p[col_num - 1]
        cell.font = font_bold
        cell.fill = fill_header
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_thin
    ws.row_dimensions[current_row].height = 20
    
    current_row += 1
    for p in pagos:
        row_values = [
            p.get('fecha_pago') or '',
            p.get('tipo_deuda') or '',
            p.get('metodo_pago') or '',
            p.get('comprobante') or '',
            p.get('monto') or 0.0
        ]
        
        for col_num, val in enumerate(row_values, 1):
            cell = ws.cell(row=current_row, column=col_num)
            cell.value = val
            cell.font = font_body
            cell.border = border_thin
            
            if col_num == 5:
                cell.number_format = '"S/" #,##0.00'
                cell.font = Font(name="Arial", size=9, bold=True, color=COLOR_SUCCESS)
                cell.alignment = Alignment(horizontal="right")
            elif col_num == 1:
                cell.alignment = Alignment(horizontal="center")
                
        ws.row_dimensions[current_row].height = 18
        current_row += 1

    # Auto-ajustar anchos de columnas
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        
        for cell in col:
            # Ignorar filas de títulos/secciones al medir
            if cell.row not in [1, 3, 9, 12] and cell.value is not None:
                val_str = str(cell.value)
                if isinstance(cell.value, float):
                    val_str = f"S/ {cell.value:,.2f}"
                max_len = max(max_len, len(val_str))
                
        ws.column_dimensions[col_letter].width = max(max_len + 4, 13)

    # Retornar bytes
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def _reporte_por_cliente():
    """Muestra el estado de cuenta y reporte detallado de un cliente específico."""
    st.subheader("👤 Estado de Cuenta Detallado por Cliente")
    st.caption("Consulte el saldo pendiente, deudas, pagos realizados y genere resúmenes para cobranza.")

    user_actual = obtener_usuario_actual()
    is_client = (user_actual and user_actual.get('rol') == 'Cliente')

    if is_client:
        id_cliente = user_actual['id']
    else:
        clientes = obtener_todos_los_clientes()
        if not clientes:
            st.info("No hay clientes registrados en el sistema.")
            return

        # Mapear selección a IDs de clientes
        opciones_clientes = {
            f"{c['nombres']} {c['apellidos']} (DNI/RUC: {c['dni_ruc']})": c['id']
            for c in clientes
        }

        seleccion_cli = st.selectbox(
            "Seleccione un Cliente:",
            options=list(opciones_clientes.keys()),
            index=0,
            key="reporte_cliente_selector"
        )
        id_cliente = opciones_clientes[seleccion_cli]
    
    # Cargar todos los detalles del cliente
    cliente = dict(obtener_cliente_por_id(id_cliente))
    deudas = [dict(d) for d in obtener_deudas_por_cliente(id_cliente)]
    pagos = [dict(p) for p in obtener_pagos_por_cliente(id_cliente)]
    gestiones = [dict(g) for g in obtener_gestiones_por_cliente(id_cliente)]
    compromisos = [dict(c) for c in obtener_compromisos_por_cliente(id_cliente)]

    # Registrar log de auditoría de la consulta
    try:
        user_actual = obtener_usuario_actual()
        if user_actual:
            registrar_log_actividad(
                user_actual['usuario'], 
                f"Consulta de Estado de Cuenta del cliente DNI/RUC {cliente['dni_ruc']} ({cliente['nombres']} {cliente['apellidos']})"
            )
    except Exception as log_err:
        pass

    # Ordenar las deudas del cliente por monto pendiente descendente usando QuickSort académico
    deudas_ordenadas = quicksort(deudas, 'monto_pendiente', ascendente=False)

    # Calcular resúmenes financieros
    total_original = sum(d['monto_original'] + d['intereses'] + d['mora'] for d in deudas_ordenadas)
    total_pendiente = sum(d['monto_pendiente'] for d in deudas_ordenadas)
    total_pagado = sum(p['monto'] for p in pagos)
    tasa_pago = (total_pagado / total_original * 100) if total_original > 0 else 0.0

    # Tarjeta de información del cliente (Colores dinámicos adaptables a temas claro/oscuro)
    st.markdown(f"""
    <div style='background: rgba(255, 255, 255, 0.04); padding: 1.5rem; border-radius: 16px; border: 1px solid rgba(255, 255, 255, 0.08); margin-bottom: 1.5rem;'>
        <h3 style='margin: 0 0 0.8rem 0; color: #6366f1; font-size: 1.3rem;'>{cliente['nombres']} {cliente['apellidos']}</h3>
        <div style='display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem;'>
            <div>
                <span style='color: #888888; font-size: 0.75rem; text-transform: uppercase; font-weight: 600;'>DNI / RUC</span><br>
                <strong style='font-size: 1rem;'>{cliente['dni_ruc']}</strong>
            </div>
            <div>
                <span style='color: #888888; font-size: 0.75rem; text-transform: uppercase; font-weight: 600;'>Celular</span><br>
                <strong style='font-size: 1rem;'>{cliente['celular'] or 'No registrado'}</strong>
            </div>
            <div>
                <span style='color: #888888; font-size: 0.75rem; text-transform: uppercase; font-weight: 600;'>Correo</span><br>
                <strong style='font-size: 1rem;'>{cliente['correo'] or 'No registrado'}</strong>
            </div>
            <div>
                <span style='color: #888888; font-size: 0.75rem; text-transform: uppercase; font-weight: 600;'>Dirección</span><br>
                <strong style='font-size: 1rem;'>{cliente['direccion'] or ''}, {cliente['distrito'] or ''} - {cliente['departamento'] or ''}</strong>
            </div>
            <div>
                <span style='color: #888888; font-size: 0.75rem; text-transform: uppercase; font-weight: 600;'>Trabajo</span><br>
                <strong style='font-size: 1rem;'>{cliente['empresa_trabajo'] or 'No especificado'}</strong>
            </div>
            <div>
                <span style='color: #888888; font-size: 0.75rem; text-transform: uppercase; font-weight: 600;'>Estado</span><br>
                <span style='background: {"rgba(16, 185, 129, 0.15)" if cliente["estado"] == "Activo" else "rgba(239, 68, 68, 0.15)"}; 
                             color: {"#10b981" if cliente["estado"] == "Activo" else "#ef4444"}; 
                             padding: 0.2rem 0.6rem; border-radius: 6px; font-size: 0.8rem; font-weight: bold; border: 1px solid {"rgba(16, 185, 129, 0.3)" if cliente["estado"] == "Activo" else "rgba(239, 68, 68, 0.3)"};'>
                    {cliente['estado']}
                </span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Fila de métricas financieras del deudor
    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    with col_m1:
        st.metric("Total Deuda Asignada", f"S/ {total_original:,.2f}", help="Monto original + intereses + mora")
    with col_m2:
        st.metric("Total Pagado", f"S/ {total_pagado:,.2f}")
    with col_m3:
        st.metric("Total Pendiente", f"S/ {total_pendiente:,.2f}")
    with col_m4:
        st.metric("Porcentaje Regularizado", f"{tasa_pago:.1f}%")

    st.write("")

    # Pestañas secundarias de detalle
    tab_deudas, tab_pagos, tab_historial, tab_cobrador = st.tabs([
        "💳 Detalle de Deudas",
        "💰 Historial de Pagos",
        "📞 Gestiones y Compromisos",
        "💬 Utilidades de Cobranza",
    ])

    with tab_deudas:
        st.subheader("💳 Detalle de Deudas Registradas (Ordenadas de Mayor a Menor)")
        if deudas_ordenadas:
            df_d = pd.DataFrame(deudas_ordenadas)
            cols_d = {
                'empresa_nombre': 'Acreedor',
                'tipo_deuda': 'Tipo de Deuda',
                'fecha_vencimiento': 'Vencimiento',
                'monto_original': 'Monto Original (S/)',
                'intereses': 'Intereses (S/)',
                'mora': 'Mora (S/)',
                'monto_pendiente': 'Pendiente (S/)',
                'estado': 'Estado'
            }
            df_d_vis = df_d[[c for c in cols_d if c in df_d.columns]].rename(columns=cols_d)
            # Formatear columnas de moneda en dataframe visible
            for m_col in ['Monto Original (S/)', 'Intereses (S/)', 'Mora (S/)', 'Pendiente (S/)']:
                if m_col in df_d_vis.columns:
                    df_d_vis[m_col] = df_d_vis[m_col].map("S/ {:,.2f}".format)
            st.dataframe(df_d_vis, use_container_width=True, hide_index=True)
            
            with st.expander("📥 Descargar Listado de Deudas de Cliente"):
                # Aquí se descarga el listado ordenado
                mostrar_opciones_descarga(df_d_vis, f"deudas_{cliente['dni_ruc']}")
        else:
            st.info("El cliente no tiene deudas registradas.")

    with tab_pagos:
        st.subheader("💰 Historial de Pagos")
        if pagos:
            df_p = pd.DataFrame(pagos)
            cols_p = {
                'fecha_pago': 'Fecha de Pago',
                'tipo_deuda': 'Deuda Aplicada',
                'monto': 'Monto Pagado (S/)',
                'metodo_pago': 'Método',
                'comprobante': 'Comprobante'
            }
            df_p_vis = df_p[[c for c in cols_p if c in df_p.columns]].rename(columns=cols_p)
            df_p_vis['Monto Pagado (S/)'] = df_p_vis['Monto Pagado (S/)'].map("S/ {:,.2f}".format)
            st.dataframe(df_p_vis, use_container_width=True, hide_index=True)
            
            with st.expander("📥 Descargar Listado de Pagos de Cliente"):
                mostrar_opciones_descarga(df_p, f"pagos_{cliente['dni_ruc']}")
        else:
            st.info("El cliente no registra pagos realizados.")

    with tab_historial:
        st.subheader("📞 Historial de Gestión de Cobranza")
        col_g1, col_g2 = st.columns(2)
        
        with col_g1:
            st.write("**📱 Historial de Contactos**")
            if gestiones:
                df_g = pd.DataFrame(gestiones)
                cols_g = {
                    'fecha': 'Fecha',
                    'hora': 'Hora',
                    'gestor': 'Gestor',
                    'medio_contacto': 'Medio',
                    'resultado': 'Resultado',
                    'observaciones': 'Detalles'
                }
                df_g_vis = df_g[[c for c in cols_g if c in df_g.columns]].rename(columns=cols_g)
                st.dataframe(df_g_vis, use_container_width=True, hide_index=True)
            else:
                st.info("No se registran gestiones de cobranza con este cliente.")
                
        with col_g2:
            st.write("**🤝 Compromisos de Pago**")
            if compromisos:
                df_c = pd.DataFrame(compromisos)
                cols_c = {
                    'fecha_compromiso': 'Fecha Registro',
                    'monto_prometido': 'Monto Prometido (S/)',
                    'fecha_prometida': 'Fecha Prometida',
                    'estado': 'Estado'
                }
                df_c_vis = df_c[[c for c in cols_c if c in df_c.columns]].rename(columns=cols_c)
                df_c_vis['Monto Prometido (S/)'] = df_c_vis['Monto Prometido (S/)'].map("S/ {:,.2f}".format)
                st.dataframe(df_c_vis, use_container_width=True, hide_index=True)
            else:
                st.info("El cliente no tiene compromisos de pago registrados.")

    with tab_cobrador:
        st.subheader("💬 Utilidades para el Gestor de Cobranza")
        st.caption("Copie plantillas para enviar resúmenes directamente al cliente.")
        
        # Generar mensaje de WhatsApp
        deudas_pend = [d for d in deudas_ordenadas if d['estado'] != 'Cancelada']
        detalles_texto = ""
        for idx, d in enumerate(deudas_pend, 1):
            acreedor = d.get('empresa_nombre') or 'Sin Acreedor'
            venc = d.get('fecha_vencimiento') or 'No definida'
            m_pend = d.get('monto_pendiente') or 0.0
            detalles_texto += f"   {idx}. {d['tipo_deuda']} con {acreedor}: S/ {m_pend:,.2f} (Vence: {venc})\n"
        
        msj_whatsapp = f"""Estimado/a {cliente['nombres']} {cliente['apellidos']},

Le saludamos de SOLICONT (Soluciones Financieras Contact). Nos comunicamos para informarle que, a la fecha, registra un saldo pendiente de pago de S/ {total_pendiente:,.2f}.

El detalle de su estado de cuenta es el siguiente:
{detalles_texto if detalles_texto else '   No registra deudas de pago pendientes.'}
Le recordamos la importancia de regularizar su situación a la brevedad para evitar incrementos por mora o afectaciones en su historial crediticio.

Si desea realizar un pago o refinanciar su deuda, por favor responda a este mensaje o contáctenos por este medio.

Atentamente,
Área de Cobranzas — SOLICONT
"""
        
        st.text_area("Mensaje de WhatsApp pre-diseñado:", value=msj_whatsapp, height=300)
        
        # Enlace directo de WhatsApp
        celular = cliente.get('celular') or ''
        celular_clean = "".join(filter(str.isdigit, celular))
        if len(celular_clean) == 9 and celular_clean.startswith('9'):
            celular_clean = "51" + celular_clean
            
        import urllib.parse
        encoded_msj = urllib.parse.quote(msj_whatsapp)
        wa_url = f"https://api.whatsapp.com/send?phone={celular_clean}&text={encoded_msj}"
        
        if celular_clean:
            st.link_button("🚀 Enviar Resumen Directamente por WhatsApp", url=wa_url, use_container_width=True, type="primary")
        else:
            st.warning("⚠️ No se puede iniciar chat de WhatsApp: El deudor no registra número de celular válido en el sistema.")
            
        st.info("💡 Consejo: También puedes copiar el texto superior y enviarlo manualmente a través de cualquier medio de comunicación.")
        
        st.divider()
        st.subheader("📄 Descargar Estado de Cuenta Oficial")
        st.caption("Obtenga el reporte oficial de deuda del deudor formateado profesionalmente en Excel o HTML Imprimible.")
        
        col_desc1, col_desc2, col_desc3 = st.columns(3)
        with col_desc1:
            try:
                excel_corp = generar_excel_estado_cuenta(cliente, deudas_ordenadas, pagos)
                st.download_button(
                    label="📥 Descargar Excel Corporativo",
                    data=excel_corp,
                    file_name=f"estado_cuenta_{cliente['dni_ruc']}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Error al generar el reporte Excel: {e}")
                
        with col_desc2:
            try:
                pdf_report = generar_pdf_estado_cuenta(cliente, deudas_ordenadas, pagos)
                st.download_button(
                    label="📥 Descargar PDF Oficial",
                    data=pdf_report,
                    file_name=f"estado_cuenta_{cliente['dni_ruc']}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Error al generar el reporte PDF: {e}")
                
        with col_desc3:
            # Generar documento HTML estilizado y optimizado para impresión
            html_report = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Estado de Cuenta — {cliente['nombres']} {cliente['apellidos']}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Arial, sans-serif;
            color: #1e293b;
            margin: 40px;
            font-size: 14px;
            line-height: 1.6;
        }}
        .header {{
            text-align: center;
            border-bottom: 3px solid #222e56;
            padding-bottom: 15px;
            margin-bottom: 25px;
        }}
        .header h1 {{
            margin: 0;
            color: #222e56;
            font-size: 26px;
            font-weight: 800;
        }}
        .header p {{
            margin: 5px 0 0 0;
            color: #64748b;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1.5px;
        }}
        .section-title {{
            background-color: #f1f5f9;
            padding: 8px 12px;
            font-weight: bold;
            color: #222e56;
            margin-top: 25px;
            border-left: 5px solid #222e56;
            text-transform: uppercase;
            font-size: 12px;
            letter-spacing: 0.5px;
        }}
        .grid-info {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            margin-top: 12px;
        }}
        .grid-info div {{
            padding: 4px 0;
        }}
        .grid-info span {{
            color: #64748b;
            font-weight: 600;
        }}
        .kpis {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
            margin-top: 15px;
            text-align: center;
        }}
        .kpi {{
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 15px;
        }}
        .kpi .num {{
            font-size: 18px;
            font-weight: bold;
            color: #222e56;
            margin-top: 5px;
        }}
        .kpi .label {{
            font-size: 10px;
            color: #64748b;
            text-transform: uppercase;
            font-weight: 600;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        th, td {{
            border: 1px solid #e2e8f0;
            padding: 10px 12px;
            text-align: left;
            font-size: 13px;
        }}
        th {{
            background-color: #f8fafc;
            color: #222e56;
            font-weight: 600;
        }}
        .footer {{
            margin-top: 50px;
            text-align: center;
            font-size: 11px;
            color: #94a3b8;
            border-top: 1px solid #e2e8f0;
            padding-top: 15px;
        }}
        .print-btn {{
            display: block;
            width: 250px;
            margin: 30px auto 0 auto;
            padding: 12px 20px;
            text-align: center;
            background: linear-gradient(135deg, #222e56, #2b3357);
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            font-size: 14px;
            box-shadow: 0 4px 12px rgba(34, 46, 86, 0.2);
            transition: all 0.2s ease;
        }}
        .print-btn:hover {{
            transform: translateY(-1px);
            box-shadow: 0 6px 16px rgba(34, 46, 86, 0.3);
        }}
        @media print {{
            .print-btn {{
                display: none;
            }}
            body {{
                margin: 0;
            }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>SOLICONT</h1>
        <p>Soluciones Financieras Contact — Estado de Cuenta Oficial</p>
    </div>
    
    <div class="section-title">Datos del Deudor</div>
    <div class="grid-info">
        <div><span>Nombre Completo:</span> {cliente['nombres']} {cliente['apellidos']}</div>
        <div><span>DNI / RUC:</span> {cliente['dni_ruc']}</div>
        <div><span>Celular:</span> {cliente['celular'] or 'No registrado'}</div>
        <div><span>Correo Electrónico:</span> {cliente['correo'] or 'No registrado'}</div>
        <div><span>Dirección:</span> {cliente['direccion'] or ''}, {cliente['distrito'] or ''} - {cliente['departamento'] or ''}</div>
        <div><span>Empresa / Trabajo:</span> {cliente['empresa_trabajo'] or 'No especificado'}</div>
    </div>
    
    <div class="section-title">Resumen de Cuenta</div>
    <div class="kpis">
        <div class="kpi">
            <div class="label">Monto Asignado</div>
            <div class="num">S/ {total_original:,.2f}</div>
        </div>
        <div class="kpi">
            <div class="label">Total Pagado</div>
            <div class="num">S/ {total_pagado:,.2f}</div>
        </div>
        <div class="kpi">
            <div class="label">Saldo Pendiente</div>
            <div class="num" style="color: #ef4444;">S/ {total_pendiente:,.2f}</div>
        </div>
        <div class="kpi">
            <div class="label">% Regularizado</div>
            <div class="num" style="color: #10b981;">{tasa_pago:.1f}%</div>
        </div>
    </div>
    
    <div class="section-title">Detalle de Deudas</div>
    <table>
        <thead>
            <tr>
                <th>Acreedor</th>
                <th>Tipo Deuda</th>
                <th>Vencimiento</th>
                <th>Monto Original</th>
                <th>Intereses</th>
                <th>Mora</th>
                <th>Saldo Pendiente</th>
                <th>Estado</th>
            </tr>
        </thead>
        <tbody>
            {"".join(f"<tr><td>{d.get('empresa_nombre') or 'Sin Acreedor'}</td><td>{d['tipo_deuda']}</td><td>{d.get('fecha_vencimiento') or ''}</td><td>S/ {d['monto_original']:,.2f}</td><td>S/ {d['intereses']:,.2f}</td><td>S/ {d['mora']:,.2f}</td><td style='font-weight: bold; color: { '#ef4444' if d['monto_pendiente'] > 0 else '#10b981' };'>S/ {d['monto_pendiente']:,.2f}</td><td>{d['estado']}</td></tr>" for d in deudas_ordenadas) if deudas_ordenadas else "<tr><td colspan='8' style='text-align: center;'>No registra deudas de pago asociadas.</td></tr>"}
        </tbody>
    </table>
    
    <div class="section-title">Detalle de Pagos Realizados</div>
    <table>
        <thead>
            <tr>
                <th>Fecha Pago</th>
                <th>Deuda Aplicada</th>
                <th>Método de Pago</th>
                <th>Comprobante</th>
                <th>Monto Abonado</th>
            </tr>
        </thead>
        <tbody>
            {"".join(f"<tr><td>{p['fecha_pago']}</td><td>{p['tipo_deuda']}</td><td>{p['metodo_pago']}</td><td>{p['comprobante'] or ''}</td><td style='font-weight: bold; color: #10b981;'>S/ {p['monto']:,.2f}</td></tr>" for p in pagos) if pagos else "<tr><td colspan='5' style='text-align: center;'>No registra pagos.</td></tr>"}
        </tbody>
    </table>
    
    <button class="print-btn" onclick="window.print()">🖨️ Imprimir Estado de Cuenta</button>
    
    <div class="footer">
        <p>Reporte generado por Solicont el {pd.Timestamp.now().strftime('%d/%m/%Y a las %H:%M')}.</p>
        <p>Este documento es una representación del estado financiero del cliente de acuerdo con los registros de la empresa.</p>
    </div>
</body>
</html>"""
            
            st.download_button(
                label="📥 Descargar HTML Imprimible",
                data=html_report,
                file_name=f"estado_cuenta_{cliente['dni_ruc']}.html",
                mime="text/html",
                use_container_width=True
            )


def mostrar_reporte_por_cliente():
    """Módulo independiente de consulta de Estado de Cuenta por Cliente."""
    _reporte_por_cliente()
