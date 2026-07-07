# src/views/gestores.py
# Vista del Módulo de Gestores y Productividad de Cobranza
# Permite evaluar y comparar el rendimiento de los gestores, analizar
# habilidades blandas, y simular la capacidad de gestión de cartera.

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, datetime
from src.database import (
    obtener_resumen_detallado_gestores,
    obtener_llamadas_por_dia_gestores,
    obtener_clientes_mas_contactados_por_gestor,
    obtener_evaluaciones_gestores,
    guardar_evaluacion_gestor,
)
from src.auth import obtener_usuario_actual
from src.algorithms import quicksort


def mostrar_gestores():
    """Renderiza el módulo completo de gestión y productividad de gestores."""

    usuario_actual = obtener_usuario_actual()

    # Control de seguridad: solo Supervisor o Administrador
    if usuario_actual['rol'] not in ['Administrador', 'Supervisor']:
        st.error("⛔ Acceso denegado. Este módulo está reservado para Administradores y Supervisores.")
        return

    st.markdown("## 👥 Productividad e Informe de Gestores")
    st.caption("Analice el rendimiento comparativo, califique habilidades blandas y simule la capacidad operativa de cobranza.")

    # Cargar datos de los gestores desde la base de datos
    datos_resumen = obtener_resumen_detallado_gestores()
    
    # Convertir a lista de diccionarios para manipulación y ordenamiento
    datos_lista = [dict(r) for r in datos_resumen]

    # Calcular la tasa de cumplimiento de compromisos y efectividad general
    for d in datos_lista:
        total_compromisos = d['compromisos_cumplidos'] + d['compromisos_incumplidos']
        d['tasa_cumplimiento'] = (d['compromisos_cumplidos'] / total_compromisos * 100) if total_compromisos > 0 else 0.0
        d['efectividad'] = (d['compromisos_cumplidos'] / d['total_gestiones'] * 100) if d['total_gestiones'] > 0 else 0.0

    if not datos_lista:
        st.warning("⚠️ No se encontraron gestores con actividades registradas en el sistema.")
        return

    # Estructurar las pestañas
    tab_rendimiento, tab_habilidades, tab_simulador = st.tabs([
        "📊 Rendimiento Comparativo",
        "📞 Llamadas y Habilidades Blandas",
        "🧮 Simulador de Capacidad",
    ])

    with tab_rendimiento:
        _render_rendimiento_comparativo(datos_lista)

    with tab_habilidades:
        _render_habilidades_y_llamadas(datos_lista, usuario_actual)

    with tab_simulador:
        _render_simulador_capacidad()


def _render_rendimiento_comparativo(datos):
    """Muestra el ranking y comparativa de productividad entre gestores."""
    st.subheader("📊 Ranking y Comparativa de Rendimiento")

    # Calcular líderes para las tarjetas KPI
    top_gestiones = max(datos, key=lambda x: x['total_gestiones']) if datos else None
    top_recuperador = max(datos, key=lambda x: x['monto_recuperado']) if datos else None
    top_compromisos = max(datos, key=lambda x: x['total_compromisos']) if datos else None
    top_cumplimiento = max(datos, key=lambda x: x['tasa_cumplimiento']) if datos else None

    # Fila de tarjetas de KPI (Métricas Premium)
    col_k1, col_k2, col_k3, col_k4 = st.columns(4)
    with col_k1:
        if top_gestiones and top_gestiones['total_gestiones'] > 0:
            st.metric("Líder en Actividad", top_gestiones['gestor_nombre'], f"{top_gestiones['total_gestiones']} gestiones")
        else:
            st.metric("Líder en Actividad", "N/A")
    with col_k2:
        if top_recuperador and top_recuperador['monto_recuperado'] > 0:
            st.metric("Mayor Recuperación", top_recuperador['gestor_nombre'], f"S/ {top_recuperador['monto_recuperado']:,.2f}")
        else:
            st.metric("Mayor Recuperación", "N/A")
    with col_k3:
        if top_compromisos and top_compromisos['total_compromisos'] > 0:
            st.metric("Más Compromisos Logrados", top_compromisos['gestor_nombre'], f"{top_compromisos['total_compromisos']} promesas")
        else:
            st.metric("Más Compromisos Logrados", "N/A")
    with col_k4:
        if top_cumplimiento and top_cumplimiento['tasa_cumplimiento'] > 0:
            st.metric("Mejor Tasa de Pago", top_cumplimiento['gestor_nombre'], f"{top_cumplimiento['tasa_cumplimiento']:.1f}% cumplido")
        else:
            st.metric("Mejor Tasa de Pago", "N/A")

    st.divider()

    # Filtros y Ordenamiento usando Algoritmo Académico (QuickSort)
    st.markdown("#### ⚙️ Ordenar Ranking de Productividad")
    col_f1, col_f2 = st.columns([2, 1])
    with col_f1:
        criterio_orden = st.selectbox(
            "Seleccione el criterio por el cual desea ordenar a los gestores:",
            [
                "Total Gestiones (mayor a menor)",
                "Compromisos Logrados (mayor a menor)",
                "Tasa de Cumplimiento de Pago (mayor a menor)",
                "Monto Recuperado (mayor a menor)"
            ]
        )
    
    # Mapear el criterio seleccionado al nombre del campo en el diccionario
    mapa_claves = {
        "Total Gestiones (mayor a menor)": "total_gestiones",
        "Compromisos Logrados (mayor a menor)": "total_compromisos",
        "Tasa de Cumplimiento de Pago (mayor a menor)": "tasa_cumplimiento",
        "Monto Recuperado (mayor a menor)": "monto_recuperado"
    }
    clave_ordenar = mapa_claves[criterio_orden]

    # Ejecutar el algoritmo académico QuickSort importado
    datos_ordenados = quicksort(datos, clave_ordenar, ascendente=False)

    # Crear tabla estructurada
    df_ranking = pd.DataFrame(datos_ordenados)
    cols_visuales = {
        'gestor_nombre': 'Gestor',
        'cargo': 'Cargo',
        'total_gestiones': 'Total Gestiones',
        'total_compromisos': 'Compromisos Logrados',
        'compromisos_cumplidos': 'Compromisos Pagados',
        'compromisos_incumplidos': 'Compromisos Rotos',
        'tasa_cumplimiento': 'Tasa Cumplimiento',
        'monto_recuperado': 'Monto Recuperado'
    }
    df_vis = df_ranking[[col for col in cols_visuales.keys() if col in df_ranking.columns]].rename(columns=cols_visuales)
    df_vis['Tasa Cumplimiento'] = df_vis['Tasa Cumplimiento'].apply(lambda x: f"{x:.1f}%")
    df_vis['Monto Recuperado'] = df_vis['Monto Recuperado'].apply(lambda x: f"S/ {x:,.2f}")

    st.dataframe(df_vis, use_container_width=True, hide_index=True)

    # Gráficos de barra comparativa
    st.divider()
    st.subheader("📈 Visualización Comparativa")
    col_g1, col_g2 = st.columns(2)

    with col_g1:
        # Gráfico de barras agrupadas: Gestiones vs Compromisos
        df_chart = pd.DataFrame(datos)
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            name='Total Gestiones',
            x=df_chart['gestor_nombre'],
            y=df_chart['total_gestiones'],
            marker_color='#6366f1',
        ))
        fig_bar.add_trace(go.Bar(
            name='Compromisos Generados',
            x=df_chart['gestor_nombre'],
            y=df_chart['total_compromisos'],
            marker_color='#f59e0b',
        ))
        fig_bar.add_trace(go.Bar(
            name='Compromisos Pagados',
            x=df_chart['gestor_nombre'],
            y=df_chart['compromisos_cumplidos'],
            marker_color='#10b981',
        ))
        fig_bar.update_layout(
            barmode='group',
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#cbd5e1',
            height=350,
            title='Gestiones, Compromisos y Pagos Logrados',
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_g2:
        # Gráfico de torta: Distribución del monto recuperado
        df_recup = pd.DataFrame(datos)
        fig_pie = px.pie(
            df_recup,
            names='gestor_nombre',
            values='monto_recuperado',
            template='plotly_dark',
            hole=0.4,
            title='Distribución de Monto Total Recuperado (S/)',
            color_discrete_sequence=px.colors.qualitative.Set3,
        )
        fig_pie.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            font_color='#cbd5e1',
            height=350,
        )
        st.plotly_chart(fig_pie, use_container_width=True)


def _render_habilidades_y_llamadas(datos_gestores, usuario_logueado):
    """Muestra el reporte de llamadas diarias, reporte por clientes y evaluación de habilidades blandas."""
    st.subheader("📞 Gestión Diaria y Habilidades Blandas")

    # 1. Timeline de Llamadas Diarias
    st.markdown("#### 📆 Llamadas Realizadas por Día")
    st.caption("Detalle cronológico de las gestiones telefónicas (Llamadas) realizadas por los gestores activos.")
    
    llamadas_dia = obtener_llamadas_por_dia_gestores()
    
    if llamadas_dia:
        df_llamadas = pd.DataFrame([dict(row) for row in llamadas_dia])
        fig_line = px.line(
            df_llamadas,
            x='fecha',
            y='total_llamadas',
            color='gestor_nombre',
            markers=True,
            template='plotly_dark',
            title='Frecuencia Diaria de Llamadas Telefónicas',
            labels={'fecha': 'Fecha', 'total_llamadas': 'Llamadas Realizadas', 'gestor_nombre': 'Gestor'}
        )
        fig_line.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#cbd5e1',
            height=320,
        )
        st.plotly_chart(fig_line, use_container_width=True)
    else:
        st.warning("No se registran gestiones telefónicas (Llamadas) en el historial de llamadas del sistema.")

    st.divider()

    # 2. Análisis por Gestor Individual (Clientes y Habilidades Blandas)
    st.subheader("👤 Reporte Individual de Gestor")
    
    nombres_gestores = {g['gestor_nombre']: g['gestor_usuario'] for g in datos_gestores}
    gestor_seleccionado_nombre = st.selectbox("Seleccione el gestor a analizar:", list(nombres_gestores.keys()))
    gestor_seleccionado_usuario = nombres_gestores[gestor_seleccionado_nombre]

    col_izq, col_der = st.columns([5, 4])

    with col_izq:
        st.markdown(f"#### 🔍 Reporte de Clientes Contactados por {gestor_seleccionado_nombre}")
        st.caption("Lista de los clientes más contactados por este gestor, indicando el número de interacciones y el último resultado.")
        
        # Selector para elegir cuántos clientes reportar (por defecto 8, según requerimiento)
        limite_clientes = st.slider("Cantidad de clientes a mostrar en reporte:", min_value=1, max_value=20, value=8, key="slider_limite_cl")
        
        clientes_contactados = obtener_clientes_mas_contactados_por_gestor(gestor_seleccionado_usuario, limite=limite_clientes)
        
        if clientes_contactados:
            df_clientes = pd.DataFrame([dict(c) for c in clientes_contactados])
            df_cl_vis = df_clientes.rename(columns={
                'dni_ruc': 'DNI/RUC',
                'cliente_nombre': 'Cliente',
                'celular': 'Celular',
                'cantidad_contactos': 'N° Contactos',
                'ultimo_contacto': 'Último Contacto',
                'ultimo_resultado': 'Resultado Reciente'
            })
            st.dataframe(df_cl_vis, use_container_width=True, hide_index=True)
        else:
            st.info("Este gestor no tiene contactos o llamadas registradas con clientes.")

    with col_der:
        st.markdown(f"#### 🤝 Perfil de Habilidades Blandas")
        st.caption("Evaluación del gestor en empatía, técnicas de negociación, comunicación, resolución de objeciones y asertividad.")

        # Obtener evaluaciones guardadas en la BD
        evaluaciones = obtener_evaluaciones_gestores()
        eval_gestor = evaluaciones.get(gestor_seleccionado_usuario, {
            'empatia': 3.0,
            'negociacion': 3.0,
            'comunicacion': 3.0,
            'resolucion': 3.0,
            'asertividad': 3.0,
            'observaciones': ''
        })

        # Dibujar gráfico radar (Spider Chart)
        habilidades = ['Empatía', 'Negociación', 'Comunicación', 'Resolución de Conflictos', 'Asertividad']
        valores = [
            eval_gestor['empatia'],
            eval_gestor['negociacion'],
            eval_gestor['comunicacion'],
            eval_gestor['resolucion'],
            eval_gestor['asertividad']
        ]
        
        # Cerrar el lazo para el gráfico radial
        valores += [valores[0]]
        habilidades += [habilidades[0]]

        fig_radar = go.Figure()
        fig_radar.add_trace(go.Scatterpolar(
            r=valores,
            theta=habilidades,
            fill='toself',
            name=gestor_seleccionado_nombre,
            line_color='#6366f1',
            fillcolor='rgba(99, 102, 241, 0.2)'
        ))
        fig_radar.update_layout(
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 5], gridcolor='rgba(255,255,255,0.15)'),
                angularaxis=dict(gridcolor='rgba(255,255,255,0.15)')
            ),
            showlegend=False,
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            height=280,
            margin=dict(t=20, b=20, l=40, r=40)
        )
        st.plotly_chart(fig_radar, use_container_width=True)

        if eval_gestor.get('observaciones'):
            st.markdown(f"**Observaciones del Supervisor:** *{eval_gestor['observaciones']}*")

        # Formulario de Calificación (Solo Supervisor y Admin)
        with st.expander("📝 Registrar/Modificar Evaluación de Habilidades Blandas"):
            with st.form("form_evaluacion"):
                st.write("Califique del 1.0 al 5.0 (siendo 5 la nota máxima):")
                emp = st.slider("Empatía (Trato cordial y escucha activa)", 1.0, 5.0, float(eval_gestor['empatia']), 0.5)
                neg = st.slider("Negociación (Habilidad de conciliar plazos/montos)", 1.0, 5.0, float(eval_gestor['negociacion']), 0.5)
                com = st.slider("Comunicación (Claridad y asertividad verbal)", 1.0, 5.0, float(eval_gestor['comunicacion']), 0.5)
                res = st.slider("Resolución (Manejo de objeciones y quejas)", 1.0, 5.0, float(eval_gestor['resolucion']), 0.5)
                ase = st.slider("Asertividad (Seguimiento profesional firme)", 1.0, 5.0, float(eval_gestor['asertividad']), 0.5)
                obs = st.text_area("Observaciones o notas de feedback:", value=eval_gestor['observaciones'], placeholder="Escriba comentarios para el gestor...")
                
                enviado = st.form_submit_button("💾 Guardar Calificación", use_container_width=True)

            if enviado:
                exito, msg = guardar_evaluacion_gestor(gestor_seleccionado_usuario, emp, neg, com, res, ase, obs)
                if exito:
                    st.success(f"✅ {msg}")
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")


def _render_simulador_capacidad():
    """Simulador dinámico para responder a las preguntas operativas y de capacidad de gestión."""
    st.subheader("🧮 Simulador de Capacidad y Cobertura Operativa")
    st.markdown("""
    Este simulador interactivo permite calcular el rendimiento del equipo de cobranza frente a una cartera asignada.
    Responde directamente a preguntas como: **"¿De una cartera de 1000 clientes y teniendo 3 gestores, cuántas gestiones hacen al día?"** 
    o cuál es el impacto en los compromisos de pago logrados y la tasa de recuperación.
    """)

    col_inputs, col_outputs = st.columns([1, 1])

    with col_inputs:
        st.markdown("#### ⚙️ Parámetros de Simulación")
        
        cartera_size = st.number_input(
            "1. Tamaño de la Cartera Total (Clientes/Cuentas):",
            min_value=10, max_value=10000, value=1000, step=50,
            help="Total de deudores en la base de datos asignada para la gestión."
        )
        
        num_gestores = st.slider(
            "2. Cantidad de Gestores Activos:",
            min_value=1, max_value=15, value=3,
            help="Número de cobradores disponibles para llamar al día."
        )
        
        gestiones_dia_gestor = st.slider(
            "3. Llamadas/Gestiones diarias por Gestor:",
            min_value=10, max_value=100, value=40, step=5,
            help="Número promedio de clientes que contacta un gestor al día."
        )
        
        tasa_promesa = st.slider(
            "4. Tasa de Compromisos de Pago Esperada (%):",
            min_value=5, max_value=60, value=15, step=1,
            help="Porcentaje de las llamadas realizadas que se convierten en una promesa de pago."
        )
        
        tasa_efectividad_pago = st.slider(
            "5. Tasa de Cumplimiento de Pago (%):",
            min_value=10, max_value=100, value=70, step=5,
            help="Porcentaje de los compromisos de pago que realmente se llegan a pagar en el día acordado."
        )

    # Realizar cálculos matemáticos en tiempo real
    gestiones_diarias_totales = num_gestores * gestiones_dia_gestor
    compromisos_diarios_esperados = gestiones_diarias_totales * (tasa_promesa / 100.0)
    pagos_efectivos_diarios = compromisos_diarios_esperados * (tasa_efectividad_pago / 100.0)
    
    # Días para llamar a todos los clientes una vez
    dias_cobertura = (cartera_size / gestiones_diarias_totales) if gestiones_diarias_totales > 0 else 0.0
    # Contactos promedio al mes por cliente (22 días hábiles de trabajo)
    contactos_mensuales = (22.0 / dias_cobertura) if dias_cobertura > 0 else 0.0

    with col_outputs:
        st.markdown("#### 📊 Resultados Proyectados de Capacidad")

        # Tarjetas de resultados principales
        st.markdown(f"""
        <div style='background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); 
                     border-radius: 12px; padding: 1.2rem; margin-bottom: 1rem;'>
            <p style='margin:0; color:#94a3b8; font-size:0.75rem; text-transform:uppercase;'>Gestiones Diarias del Equipo</p>
            <h2 style='margin:0.2rem 0 0 0; color:#6366f1; font-size:2rem; font-weight:700;'>{gestiones_diarias_totales} gestiones / día</h2>
            <p style='margin:0.3rem 0 0 0; color:#64748b; font-size:0.75rem;'>Calculado como: {num_gestores} gestores × {gestiones_dia_gestor} llamadas c/u</p>
        </div>
        """, unsafe_allow_html=True)

        col_c1, col_c2 = st.columns(2)
        with col_c1:
            st.metric(
                "Promesas de Pago Diarias",
                f"{compromisos_diarios_esperados:.1f}",
                help=f"{tasa_promesa}% de las llamadas totales"
            )
        with col_c2:
            st.metric(
                "Pagos Efectuados al Día",
                f"{pagos_efectivos_diarios:.1f}",
                help=f"{tasa_efectividad_pago}% de los compromisos son pagados en la fecha pactada"
            )

        st.metric(
            "Plazo de Cobertura de Cartera",
            f"{dias_cobertura:.1f} días",
            help="Días laborables requeridos para contactar una vez a toda la cartera de clientes."
        )

        # Recomendación del Analista Operativo
        st.markdown("#### 💡 Recomendación de Capacidad")
        if dias_cobertura > 10.0:
            st.warning(f"⚠️ **Cobertura lenta:** Tomará **{dias_cobertura:.1f} días** cubrir la cartera. Un cliente recibirá menos de **{contactos_mensuales:.1f} llamadas** al mes. Se recomienda incrementar la cantidad de gestores o subir la meta de llamadas diarias.")
        elif 5.0 <= dias_cobertura <= 10.0:
            st.info(f"ℹ️ **Capacidad óptima:** La cartera de {cartera_size} clientes se cubre en **{dias_cobertura:.1f} días** hábiles. Cada cliente será contactado en promedio **{contactos_mensuales:.1f} veces** al mes, logrando una frecuencia saludable de cobranza.")
        else:
            st.success(f"✅ **Cobertura de Alta Frecuencia:** Cobertura veloz de la cartera en solo **{dias_cobertura:.1f} días** (promedio de **{contactos_mensuales:.1f} contactos** mensuales por cliente). Ideal para carteras vencidas que requieren alta insistencia.")

    # Gráfico de proyección de cobertura acumulada
    st.divider()
    st.subheader("📅 Proyección de Cobertura de Cartera a 20 Días")
    
    dias_eje = [1, 5, 10, 15, 20]
    clientes_cubiertos = [min(cartera_size, gestiones_diarias_totales * d) for d in dias_eje]
    cobertura_porcentaje = [round((cc / cartera_size * 100), 1) for cc in clientes_cubiertos]

    df_proj = pd.DataFrame({
        'Días': [f"Días {d}" for d in dias_eje],
        'Porcentaje Cobertura (%)': cobertura_porcentaje,
        'Clientes Contactados': clientes_cubiertos
    })

    fig_proj = px.bar(
        df_proj,
        x='Días',
        y='Porcentaje Cobertura (%)',
        text='Porcentaje Cobertura (%)',
        color='Porcentaje Cobertura (%)',
        color_continuous_scale='GnBu',
        labels={'Porcentaje Cobertura (%)': '% Cobertura de Cartera'},
        template='plotly_dark'
    )
    fig_proj.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font_color='#cbd5e1',
        height=320,
        coloraxis_showscale=False
    )
    fig_proj.update_traces(
        textposition='outside', 
        texttemplate='%{text}%'
    )
    st.plotly_chart(fig_proj, use_container_width=True)
