# src/views/deudas.py
# Vista del Módulo de Deudas
# Permite registrar y consultar deudas de los clientes,
# así como actualizar saldos tras registrar un pago.

import streamlit as st
import pandas as pd
from src.database import (
    obtener_todos_los_clientes,
    obtener_todas_las_deudas,
    obtener_deudas_por_cliente,
    obtener_todas_las_empresas,
    insertar_deuda,
)

# Tipos de deuda disponibles en el sistema
TIPOS_DEUDA = ["Préstamo Personal", "Tarjeta de Crédito", "Préstamo Hipotecario",
               "Préstamo Vehicular", "Servicio", "Factura", "Otro"]

ESTADOS_DEUDA = ["Pendiente", "En negociación", "Cancelada"]


def mostrar_deudas():
    """Renderiza el módulo completo de gestión de deudas."""

    st.markdown("## 💳 Gestión de Deudas")
    st.caption("Registre nuevas deudas, consulte el historial y actualice saldos.")

    tab_lista, tab_registro, tab_cliente = st.tabs([
        "📋 Todas las Deudas",
        "➕ Registrar Deuda",
        "🔍 Deudas por Cliente",
    ])

    with tab_lista:
        _listar_todas_deudas()

    with tab_registro:
        _formulario_registrar_deuda()

    with tab_cliente:
        _deudas_por_cliente_vista()


def _listar_todas_deudas():
    """Muestra el listado completo de deudas con filtros."""

    st.subheader("📋 Listado General de Deudas")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        filtro_estado = st.selectbox(
            "Filtrar por estado:", ["Todos"] + ESTADOS_DEUDA, key="filtro_est_deuda"
        )
    with col_f2:
        filtro_tipo = st.selectbox(
            "Filtrar por tipo:", ["Todos"] + TIPOS_DEUDA, key="filtro_tipo_deuda"
        )

    # Obtener todas las deudas con información del cliente
    deudas = obtener_todas_las_deudas()
    lista = [dict(d) for d in deudas]

    # Aplicar filtros
    if filtro_estado != "Todos":
        lista = [d for d in lista if d['estado'] == filtro_estado]
    if filtro_tipo != "Todos":
        lista = [d for d in lista if d['tipo_deuda'] == filtro_tipo]

    # Calcular totales del filtro actual
    total_pendiente = sum(d['monto_pendiente'] for d in lista if d['estado'] != 'Cancelada')
    st.info(f"📊 **{len(lista)}** deudas encontradas | 💰 Total pendiente: **S/ {total_pendiente:,.2f}**")

    if lista:
        df = pd.DataFrame(lista)
        columnas = {
            'id': 'ID',
            'cliente_nombre': 'Cliente',
            'dni_ruc': 'DNI/RUC',
            'empresa_nombre': 'Empresa Acreedora',
            'tipo_deuda': 'Tipo',
            'monto_original': 'Monto Original (S/)',
            'intereses': 'Intereses (S/)',
            'mora': 'Mora (S/)',
            'monto_pendiente': 'Pendiente (S/)',
            'estado': 'Estado',
            'fecha_vencimiento': 'Vencimiento',
        }
        df_vis = df[[c for c in columnas if c in df.columns]].rename(columns=columnas)

        # Formatear montos
        for col in ['Monto Original (S/)', 'Intereses (S/)', 'Mora (S/)', 'Pendiente (S/)']:
            if col in df_vis.columns:
                df_vis[col] = df_vis[col].apply(lambda x: f"{x:,.2f}")

        st.dataframe(df_vis, use_container_width=True, hide_index=True)
    else:
        st.warning("No hay deudas con los filtros seleccionados.")


def _formulario_registrar_deuda():
    """Formulario para registrar una nueva deuda."""

    st.subheader("➕ Registrar Nueva Deuda")

    # Cargar lista de clientes para el selector
    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.warning("Primero debe registrar al menos un cliente.")
        return

    opciones_clientes = {
        f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
        for c in clientes if c['estado'] == 'Activo'
    }

    # Cargar empresas acreedoras
    empresas = obtener_todas_las_empresas()
    opciones_empresas = {"(Sin empresa)": None}
    opciones_empresas.update({e['razon_social']: e['id'] for e in empresas})

    with st.form("form_nueva_deuda", clear_on_submit=True):
        st.markdown("#### 👤 Cliente y Empresa")
        col1, col2 = st.columns(2)
        with col1:
            cliente_sel = st.selectbox("Cliente deudor *", list(opciones_clientes.keys()))
        with col2:
            empresa_sel = st.selectbox("Empresa acreedora", list(opciones_empresas.keys()))

        st.markdown("#### 📋 Datos de la Deuda")
        col3, col4, col5 = st.columns(3)
        with col3:
            tipo_deuda = st.selectbox("Tipo de deuda *", TIPOS_DEUDA)
        with col4:
            fecha_vcto = st.date_input("Fecha de vencimiento *", format="DD/MM/YYYY")
        with col5:
            estado_deuda = st.selectbox("Estado inicial", ESTADOS_DEUDA)

        st.markdown("#### 💰 Montos")
        col6, col7, col8 = st.columns(3)
        with col6:
            monto_orig = st.number_input("Monto original (S/) *", min_value=0.01,
                                         step=0.01, format="%.2f")
        with col7:
            intereses = st.number_input("Intereses (S/)", min_value=0.0,
                                        step=0.01, format="%.2f")
        with col8:
            mora = st.number_input("Mora (S/)", min_value=0.0,
                                   step=0.01, format="%.2f")

        # Calcular monto total pendiente automáticamente
        monto_total = monto_orig + intereses + mora
        st.info(f"💳 **Monto Total Pendiente calculado: S/ {monto_total:,.2f}**")

        enviado = st.form_submit_button("💾 Registrar Deuda", use_container_width=True)

    if enviado:
        if not cliente_sel or monto_orig <= 0:
            st.error("❌ Seleccione un cliente y verifique que el monto sea mayor a 0.")
            return

        id_cliente = opciones_clientes[cliente_sel]
        id_empresa  = opciones_empresas[empresa_sel]

        exito, msg = insertar_deuda(
            id_cliente, id_empresa, tipo_deuda, str(fecha_vcto),
            monto_orig, intereses, mora, monto_total, estado_deuda
        )
        if exito:
            st.success(f"✅ {msg}")
        else:
            st.error(f"❌ {msg}")


def _deudas_por_cliente_vista():
    """Muestra las deudas de un cliente específico seleccionado."""

    st.subheader("🔍 Historial de Deudas por Cliente")

    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.info("No hay clientes registrados.")
        return

    opciones = {f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
                for c in clientes}
    cliente_sel = st.selectbox("Seleccionar cliente:", list(opciones.keys()), key="sel_cli_deudas")
    id_cliente = opciones[cliente_sel]

    deudas = obtener_deudas_por_cliente(id_cliente)

    if deudas:
        total = sum(d['monto_pendiente'] for d in deudas if d['estado'] != 'Cancelada')
        st.metric("💰 Total Pendiente del Cliente", f"S/ {total:,.2f}")

        for deuda in deudas:
            d = dict(deuda)
            color = {"Pendiente": "🔴", "En negociación": "🟡", "Cancelada": "🟢"}.get(d['estado'], "⚪")
            with st.expander(f"{color} {d['tipo_deuda']} — S/ {d['monto_pendiente']:,.2f} ({d['estado']})"):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Monto Original", f"S/ {d['monto_original']:,.2f}")
                with col2:
                    st.metric("Intereses", f"S/ {d['intereses']:,.2f}")
                with col3:
                    st.metric("Mora", f"S/ {d['mora']:,.2f}")
                st.caption(f"Vencimiento: {d['fecha_vencimiento']} | Empresa: {d.get('empresa_nombre', 'N/A')}")
    else:
        st.info(f"El cliente seleccionado no tiene deudas registradas.")
