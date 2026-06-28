# src/views/dashboard.py
# Vista del Panel de Control (Dashboard)
# Muestra métricas clave y gráficos interactivos del sistema

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from src.database import (
    obtener_estadisticas_generales,
    obtener_recuperacion_mensual,
    obtener_deudas_por_estado,
    obtener_todos_los_seguimientos,
)
from src.auth import obtener_usuario_actual


def mostrar_dashboard():
    """Renderiza el panel de control con KPIs y gráficos."""

    usuario = obtener_usuario_actual()

    # Encabezado de bienvenida
    st.markdown(f"""
        <div style='padding: 1.2rem 0 0.5rem 0;'>
            <h2 style='color: #e2e8f0; margin: 0; font-size: 1.8rem;'>
                👋 Bienvenido, {usuario['nombre']}
            </h2>
            <p style='color: #94a3b8; margin: 0.3rem 0 0 0; font-size: 0.95rem;'>
                Panel de Control — Sistema de Gestión de Cobranza <b>Solicont</b>
            </p>
        </div>
    """, unsafe_allow_html=True)

    st.divider()

    # Obtener estadísticas de la base de datos
    stats = obtener_estadisticas_generales()

    # SECCIÓN 1: KPIs (Tarjetas de métricas principales)
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="👥 Clientes Activos",
            value=stats['total_clientes'],
            help="Total de clientes con estado Activo"
        )

    with col2:
        monto_pendiente = stats['monto_total_pendiente']
        st.metric(
            label="💳 Cartera Pendiente",
            value=f"S/ {monto_pendiente:,.2f}",
            help="Suma total de deudas pendientes de cobro"
        )

    with col3:
        monto_rec = stats['monto_recuperado']
        st.metric(
            label="✅ Total Recuperado",
            value=f"S/ {monto_rec:,.2f}",
            help="Monto total cobrado hasta la fecha"
        )

    with col4:
        st.metric(
            label="📅 Seguimientos Hoy",
            value=stats['seguimientos_hoy'],
            delta=f"{stats['gestiones_hoy']} gestiones hoy",
            help="Seguimientos pendientes para hoy"
        )

    # Segunda fila de KPIs
    col5, col6, col7, col8 = st.columns(4)

    with col5:
        st.metric(
            label="🤝 Compromisos Activos",
            value=stats['compromisos_pendientes'],
            help="Compromisos de pago aún pendientes"
        )

    with col6:
        total_deudas = stats['total_deudas_activas']
        st.metric(
            label="📋 Deudas Activas",
            value=total_deudas,
            help="Total de deudas no canceladas"
        )

    with col7:
        # Tasa de recuperación
        total_cartera = monto_pendiente + monto_rec
        if total_cartera > 0:
            tasa = (monto_rec / total_cartera) * 100
        else:
            tasa = 0
        st.metric(
            label="📈 Tasa Recuperación",
            value=f"{tasa:.1f}%",
            help="Porcentaje del total de cartera recuperado"
        )

    with col8:
        st.metric(
            label="📞 Gestiones del Día",
            value=stats['gestiones_hoy'],
            help="Gestiones de cobranza realizadas hoy"
        )

    st.divider()

    # SECCIÓN 2: Gráficos (Fila doble)
    col_graf1, col_graf2 = st.columns([3, 2])

    with col_graf1:
        st.subheader("📊 Recuperación de Cartera Mensual")
        datos_mes = obtener_recuperacion_mensual()

        if datos_mes:
            df_mes = pd.DataFrame(
                [(dict(fila)['mes'], dict(fila)['total_recuperado']) for fila in datos_mes],
                columns=['Mes', 'Total Recuperado (S/)']
            )
            fig_linea = px.area(
                df_mes,
                x='Mes',
                y='Total Recuperado (S/)',
                color_discrete_sequence=['#6366f1'],
                template='plotly_dark',
            )
            fig_linea.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='#cbd5e1',
                margin=dict(l=0, r=0, t=10, b=0),
                height=280,
            )
            fig_linea.update_traces(fillcolor='rgba(99, 102, 241, 0.2)')
            st.plotly_chart(fig_linea, use_container_width=True)
        else:
            st.info("Aún no hay pagos registrados para mostrar el gráfico de recuperación.")

    with col_graf2:
        st.subheader("🥧 Estado de Deudas")
        datos_estado = obtener_deudas_por_estado()

        if datos_estado:
            df_estado = pd.DataFrame(
                [(dict(f)['estado'], dict(f)['cantidad'], dict(f)['total']) for f in datos_estado],
                columns=['Estado', 'Cantidad', 'Total (S/)']
            )
            colores_mapa = {
                'Pendiente':       '#f59e0b',
                'En negociación':  '#6366f1',
                'Cancelada':       '#10b981',
            }
            colores = [colores_mapa.get(e, '#94a3b8') for e in df_estado['Estado']]
            fig_torta = px.pie(
                df_estado,
                names='Estado',
                values='Cantidad',
                color='Estado',
                color_discrete_map=colores_mapa,
                template='plotly_dark',
                hole=0.45,
            )
            fig_torta.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='#cbd5e1',
                margin=dict(l=0, r=0, t=10, b=0),
                height=280,
                showlegend=True,
                legend=dict(orientation='v', x=1, y=0.5),
            )
            st.plotly_chart(fig_torta, use_container_width=True)
        else:
            st.info("No hay datos de deudas para mostrar.")

    # SECCIÓN 3: Seguimientos pendientes próximos
    st.subheader("⏰ Próximos Seguimientos Pendientes")
    todos_seguimientos = obtener_todos_los_seguimientos()

    pendientes = [dict(s) for s in todos_seguimientos if s['estado'] == 'Pendiente']

    if pendientes:
        df_seg = pd.DataFrame(pendientes[:8])  # Mostrar máximo 8
        df_seg = df_seg[['fecha_programada', 'cliente_nombre', 'motivo', 'responsable', 'celular']]
        df_seg.columns = ['Fecha', 'Cliente', 'Motivo', 'Responsable', 'Celular']
        st.dataframe(df_seg, use_container_width=True, hide_index=True)
    else:
        st.success("✅ No hay seguimientos pendientes por realizar.")
