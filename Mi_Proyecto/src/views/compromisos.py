# src/views/compromisos.py
# Vista del Módulo de Compromisos de Pago
# Muestra y gestiona los compromisos registrados, permite
# marcarlos como cumplidos o incumplidos y ver vencimientos.

import streamlit as st
import pandas as pd
from datetime import date
from src.database import (
    obtener_todos_los_clientes,
    obtener_todos_los_compromisos,
    obtener_compromisos_por_cliente,
    insertar_compromiso,
    actualizar_estado_compromiso,
)
from src.algorithms import ordenar_compromisos_por_fecha

ESTADOS_COMPROMISO = ["Pendiente", "Cumplido", "Incumplido"]


def mostrar_compromisos():
    """Renderiza el módulo de compromisos de pago."""

    st.markdown("## 🤝 Compromisos de Pago")
    st.caption("Gestione las promesas de pago realizadas por los clientes y controle su cumplimiento.")

    tab_lista, tab_nuevo, tab_control = st.tabs([
        "📋 Lista de Compromisos",
        "➕ Registrar Compromiso",
        "✅ Control de Cumplimiento",
    ])

    with tab_lista:
        _listar_compromisos()

    with tab_nuevo:
        _formulario_nuevo_compromiso()

    with tab_control:
        _control_cumplimiento()


def _listar_compromisos():
    """Lista todos los compromisos con filtros y ordenamiento."""

    st.subheader("📋 Todos los Compromisos de Pago")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        filtro_estado = st.selectbox(
            "Estado:", ["Todos"] + ESTADOS_COMPROMISO, key="filtro_est_comp"
        )
    with col_f2:
        ordenar_por = st.selectbox(
            "Ordenar por:", ["Fecha prometida (próxima primero)", "Monto (mayor primero)"],
            key="ord_comp"
        )

    compromisos = obtener_todos_los_compromisos()
    lista = [dict(c) for c in compromisos]

    # Aplicar filtro de estado
    if filtro_estado != "Todos":
        lista = [c for c in lista if c['estado'] == filtro_estado]

    # Aplicar ordenamiento usando MergeSort (algoritmo académico)
    if "Fecha" in ordenar_por:
        # Usar MergeSort para ordenar por fecha (estable para fechas)
        lista = ordenar_compromisos_por_fecha(lista)
    else:
        # Ordenar por monto (mayor a menor usando QuickSort)
        from src.algorithms import quicksort
        lista = quicksort(lista, 'monto_prometido', ascendente=False)

    # Calcular totales
    total_prometido = sum(c['monto_prometido'] for c in lista)
    pendientes_hoy = [c for c in lista
                      if c['estado'] == 'Pendiente' and c['fecha_prometida'] <= str(date.today())]

    col_m1, col_m2, col_m3 = st.columns(3)
    with col_m1:
        st.metric("Total Compromisos", len(lista))
    with col_m2:
        st.metric("Monto Total Prometido", f"S/ {total_prometido:,.2f}")
    with col_m3:
        st.metric("⚠️ Vencidos Hoy", len(pendientes_hoy))

    if lista:
        df = pd.DataFrame(lista)
        cols = {
            'id': 'ID',
            'fecha_compromiso': 'Fecha Compromiso',
            'fecha_prometida': 'Fecha Prometida',
            'cliente_nombre': 'Cliente',
            'dni_ruc': 'DNI/RUC',
            'celular': 'Celular',
            'monto_prometido': 'Monto (S/)',
            'estado': 'Estado',
        }
        df_vis = df[[c for c in cols if c in df.columns]].rename(columns=cols)
        df_vis['Monto (S/)'] = df_vis['Monto (S/)'].apply(lambda x: f"{x:,.2f}")
        st.dataframe(df_vis, use_container_width=True, hide_index=True)
    else:
        st.warning("No hay compromisos con los filtros seleccionados.")


def _formulario_nuevo_compromiso():
    """Formulario manual para registrar un nuevo compromiso."""

    st.subheader("➕ Registrar Compromiso de Pago")
    st.info("💡 Los compromisos también se generan automáticamente al registrar una gestión con resultado 'Promesa de pago'.")

    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.warning("Primero debe registrar clientes.")
        return

    opciones = {f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
                for c in clientes}

    with st.form("form_nuevo_compromiso", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            cliente_sel = st.selectbox("Cliente *", list(opciones.keys()))
        with col2:
            estado_ini = st.selectbox("Estado", ESTADOS_COMPROMISO)

        col3, col4, col5 = st.columns(3)
        with col3:
            fecha_comp = st.date_input("Fecha del compromiso *", value=date.today(), format="DD/MM/YYYY")
        with col4:
            monto_prom = st.number_input("Monto prometido (S/) *", min_value=0.01, step=0.01, format="%.2f")
        with col5:
            fecha_prom = st.date_input("Fecha prometida de pago *", value=None, format="DD/MM/YYYY")

        enviado = st.form_submit_button("💾 Registrar Compromiso", use_container_width=True)

    if enviado:
        if not fecha_prom:
            st.error("❌ Ingrese la fecha prometida de pago.")
            return

        id_cliente = opciones[cliente_sel]
        exito, msg = insertar_compromiso(
            id_cliente, None, str(fecha_comp),
            monto_prom, str(fecha_prom), estado_ini
        )
        if exito:
            st.success(f"✅ {msg}")
        else:
            st.error(f"❌ {msg}")


def _control_cumplimiento():
    """Permite actualizar el estado de los compromisos pendientes."""

    st.subheader("✅ Control de Cumplimiento de Compromisos")

    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.info("No hay clientes registrados.")
        return

    opciones = {f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
                for c in clientes}
    cliente_sel = st.selectbox("Seleccionar cliente:", list(opciones.keys()), key="sel_cl_comp")
    id_cliente  = opciones[cliente_sel]

    compromisos = obtener_compromisos_por_cliente(id_cliente)

    if not compromisos:
        st.info("Este cliente no tiene compromisos registrados.")
        return

    for comp in compromisos:
        c = dict(comp)
        # Colorear según estado y vencimiento
        hoy = str(date.today())
        vencido = c['fecha_prometida'] < hoy and c['estado'] == 'Pendiente'

        estado_badge = {
            'Pendiente':   "🟡 Pendiente",
            'Cumplido':    "🟢 Cumplido",
            'Incumplido':  "🔴 Incumplido",
        }.get(c['estado'], c['estado'])

        titulo = f"{estado_badge} {'⚠️ VENCIDO' if vencido else ''} — S/ {c['monto_prometido']:,.2f} para el {c['fecha_prometida']}"

        with st.expander(titulo):
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Fecha compromiso:** {c['fecha_compromiso']}")
                st.write(f"**Monto prometido:** S/ {c['monto_prometido']:,.2f}")
            with col2:
                st.write(f"**Fecha prometida:** {c['fecha_prometida']}")
                st.write(f"**Estado actual:** {c['estado']}")

            if c['estado'] == 'Pendiente':
                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button("✅ Marcar como Cumplido", key=f"cum_{c['id']}"):
                        actualizar_estado_compromiso(c['id'], 'Cumplido')
                        st.success("Compromiso marcado como Cumplido.")
                        st.rerun()
                with col_btn2:
                    if st.button("❌ Marcar como Incumplido", key=f"inc_{c['id']}"):
                        actualizar_estado_compromiso(c['id'], 'Incumplido')
                        st.warning("Compromiso marcado como Incumplido.")
                        st.rerun()
