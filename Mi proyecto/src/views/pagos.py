# src/views/pagos.py
# Vista del Módulo de Pagos
# Registra pagos realizados por clientes y actualiza
# automáticamente el saldo pendiente de la deuda.

import streamlit as st
import pandas as pd
from datetime import date
from src.database import (
    obtener_todos_los_clientes,
    obtener_deudas_por_cliente,
    obtener_todos_los_pagos,
    obtener_pagos_por_cliente,
    insertar_pago,
    actualizar_monto_pendiente,
)

METODOS_PAGO = ["Efectivo", "Transferencia Bancaria", "Yape", "Plin",
                "Depósito en cuenta", "Cheque", "Otro"]


def mostrar_pagos():
    """Renderiza el módulo de registro y consulta de pagos."""

    st.markdown("## 💰 Registro de Pagos")
    st.caption("Registre los pagos realizados por los clientes y actualice los saldos de deuda.")

    tab_registrar, tab_historial, tab_cliente = st.tabs([
        "💳 Registrar Pago",
        "📋 Historial de Pagos",
        "🔍 Pagos por Cliente",
    ])

    with tab_registrar:
        _formulario_registrar_pago()

    with tab_historial:
        _listar_todos_pagos()

    with tab_cliente:
        _pagos_por_cliente()


def _formulario_registrar_pago():
    """Formulario para registrar un pago y actualizar la deuda."""

    st.subheader("💳 Registrar Nuevo Pago")

    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.warning("No hay clientes registrados.")
        return

    opciones_clientes = {
        f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
        for c in clientes
    }

    # Selector de cliente (fuera del form para poder actualizar deudas dinámicamente)
    cliente_sel = st.selectbox("Cliente *", list(opciones_clientes.keys()), key="sel_cl_pago")
    id_cliente  = opciones_clientes[cliente_sel]

    # Cargar deudas pendientes del cliente seleccionado
    deudas_cliente = obtener_deudas_por_cliente(id_cliente)
    deudas_pendientes = [d for d in deudas_cliente if d['estado'] != 'Cancelada']

    if not deudas_pendientes:
        st.info("Este cliente no tiene deudas pendientes de pago.")
        return

    opciones_deudas = {
        f"{d['tipo_deuda']} — S/ {d['monto_pendiente']:,.2f} pendiente": d['id']
        for d in deudas_pendientes
    }

    with st.form("form_pago", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            deuda_sel = st.selectbox("Deuda a abonar *", list(opciones_deudas.keys()))
        with col2:
            fecha_pago = st.date_input("Fecha del pago *", value=date.today(), format="DD/MM/YYYY")

        col3, col4, col5 = st.columns(3)
        with col3:
            monto_pago = st.number_input("Monto pagado (S/) *", min_value=0.01,
                                          step=0.01, format="%.2f")
        with col4:
            metodo = st.selectbox("Método de pago *", METODOS_PAGO)
        with col5:
            comprobante = st.text_input("N° Comprobante/Referencia", placeholder="TRF-2024-001")

        enviado = st.form_submit_button("💾 Registrar Pago", use_container_width=True)

    if enviado:
        if monto_pago <= 0:
            st.error("❌ El monto del pago debe ser mayor a cero.")
            return

        id_deuda = opciones_deudas[deuda_sel]

        # Encontrar la deuda seleccionada para calcular nuevo saldo
        deuda_obj = next((d for d in deudas_pendientes if d['id'] == id_deuda), None)

        if not deuda_obj:
            st.error("❌ No se encontró la deuda seleccionada.")
            return

        nuevo_saldo = deuda_obj['monto_pendiente'] - monto_pago

        # Determinar nuevo estado según el saldo resultante
        if nuevo_saldo <= 0:
            nuevo_estado = "Cancelada"
            nuevo_saldo  = 0  # No permitir saldo negativo
        else:
            nuevo_estado = "En negociación"  # Abono parcial

        # Registrar el pago en la tabla de pagos
        exito, msg = insertar_pago(id_cliente, id_deuda, str(fecha_pago),
                                   monto_pago, metodo, comprobante)

        if exito:
            # Actualizar el saldo pendiente de la deuda
            actualizar_monto_pendiente(id_deuda, nuevo_saldo, nuevo_estado)

            if nuevo_estado == "Cancelada":
                st.success(f"🎉 ¡Deuda cancelada completamente! {msg}")
                st.balloons()
            else:
                st.success(f"✅ {msg} — Nuevo saldo pendiente: **S/ {nuevo_saldo:,.2f}**")
        else:
            st.error(f"❌ {msg}")


def _listar_todos_pagos():
    """Lista el historial completo de pagos."""

    st.subheader("📋 Historial General de Pagos")

    pagos = obtener_todos_los_pagos()
    lista = [dict(p) for p in pagos]

    total_pagado = sum(p['monto'] for p in lista)
    st.metric("💰 Total Cobrado", f"S/ {total_pagado:,.2f}")

    if lista:
        df = pd.DataFrame(lista)
        cols = {
            'id': 'ID',
            'fecha_pago': 'Fecha',
            'cliente_nombre': 'Cliente',
            'tipo_deuda': 'Tipo Deuda',
            'monto': 'Monto Pagado (S/)',
            'metodo_pago': 'Método',
            'comprobante': 'Comprobante',
        }
        df_vis = df[[c for c in cols if c in df.columns]].rename(columns=cols)
        df_vis['Monto Pagado (S/)'] = df_vis['Monto Pagado (S/)'].apply(lambda x: f"{x:,.2f}")
        st.dataframe(df_vis, use_container_width=True, hide_index=True)
    else:
        st.info("No hay pagos registrados aún.")


def _pagos_por_cliente():
    """Muestra el historial de pagos de un cliente."""

    st.subheader("🔍 Pagos por Cliente")

    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.info("No hay clientes registrados.")
        return

    opciones = {f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
                for c in clientes}
    cliente_sel = st.selectbox("Seleccionar cliente:", list(opciones.keys()), key="sel_cl_pago_hist")
    id_cliente  = opciones[cliente_sel]

    pagos = obtener_pagos_por_cliente(id_cliente)

    if pagos:
        total = sum(p['monto'] for p in pagos)
        st.metric("Total pagado por este cliente", f"S/ {total:,.2f}")

        for pago in pagos:
            p = dict(pago)
            st.markdown(f"""
            <div style='border-left: 3px solid #10b981; padding: 0.5rem 1rem;
                         margin: 0.5rem 0; background: rgba(16,185,129,0.05); border-radius: 0 8px 8px 0;'>
                <b>💵 {p['fecha_pago']}</b> — S/ {p['monto']:,.2f} ({p['metodo_pago']})<br>
                <span style='color: #94a3b8;'>Deuda: {p['tipo_deuda']} |
                Comprobante: {p.get('comprobante', 'N/A')}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("Este cliente no tiene pagos registrados.")
