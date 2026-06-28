# src/views/seguimientos.py
# Vista del Módulo de Seguimientos
# Programa futuras llamadas y gestiones, organiza el trabajo
# diario de los gestores de cobranza.

import streamlit as st
import pandas as pd
from datetime import date
from src.database import (
    obtener_todos_los_clientes,
    obtener_todos_los_seguimientos,
    obtener_seguimientos_por_cliente,
    insertar_seguimiento,
    actualizar_estado_seguimiento,
)
from src.auth import obtener_usuario_actual

ESTADOS_SEGUIMIENTO = ["Pendiente", "Realizado", "Cancelado"]
MOTIVOS_SEGUIMIENTO = [
    "Verificar promesa de pago",
    "Recordatorio de vencimiento",
    "Seguimiento de negociación",
    "Verificar pago realizado",
    "Nuevo intento de contacto",
    "Revisión de acuerdo de pago",
    "Otro",
]


def mostrar_seguimientos():
    """Renderiza el módulo de seguimientos programados."""

    st.markdown("## 📅 Seguimientos Programados")
    st.caption("Organice las próximas acciones de cobranza y el trabajo diario de los gestores.")

    tab_hoy, tab_todos, tab_nuevo, tab_cliente = st.tabs([
        "📌 Para Hoy",
        "📋 Todos",
        "➕ Programar Seguimiento",
        "🔍 Por Cliente",
    ])

    with tab_hoy:
        _seguimientos_para_hoy()

    with tab_todos:
        _listar_todos_seguimientos()

    with tab_nuevo:
        _formulario_nuevo_seguimiento()

    with tab_cliente:
        _seguimientos_por_cliente()


def _seguimientos_para_hoy():
    """Muestra los seguimientos pendientes para hoy."""

    st.subheader("📌 Seguimientos Pendientes para Hoy")
    hoy = str(date.today())

    todos = obtener_todos_los_seguimientos()
    # Filtrar seguimientos pendientes cuya fecha sea hoy o pasada
    pendientes_hoy = [dict(s) for s in todos
                      if s['estado'] == 'Pendiente' and s['fecha_programada'] <= hoy]

    if pendientes_hoy:
        st.warning(f"⚠️ Tienes **{len(pendientes_hoy)}** seguimiento(s) pendiente(s) para hoy o atrasados.")

        for seg in pendientes_hoy:
            atrasado = seg['fecha_programada'] < hoy
            titulo = (f"{'🔴 ATRASADO' if atrasado else '🟡 HOY'} — "
                      f"{seg['cliente_nombre']} — {seg['motivo']}")

            with st.expander(titulo):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.write(f"**Fecha:** {seg['fecha_programada']}")
                with col2:
                    st.write(f"**Celular:** {seg['celular']}")
                with col3:
                    st.write(f"**Responsable:** {seg['responsable']}")

                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    if st.button("✅ Marcar como Realizado", key=f"real_{seg['id']}"):
                        actualizar_estado_seguimiento(seg['id'], 'Realizado')
                        st.success("Seguimiento marcado como Realizado.")
                        st.rerun()
                with col_btn2:
                    if st.button("❌ Cancelar", key=f"canc_{seg['id']}"):
                        actualizar_estado_seguimiento(seg['id'], 'Cancelado')
                        st.info("Seguimiento cancelado.")
                        st.rerun()
    else:
        st.success("✅ ¡No hay seguimientos pendientes para hoy!")


def _listar_todos_seguimientos():
    """Lista todos los seguimientos con filtros."""

    st.subheader("📋 Todos los Seguimientos")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        filtro_estado = st.selectbox(
            "Estado:", ["Todos"] + ESTADOS_SEGUIMIENTO, key="filtro_est_seg"
        )
    with col_f2:
        usuario_actual = obtener_usuario_actual()
        filtro_resp = st.selectbox(
            "Responsable:", ["Todos", usuario_actual['nombre']], key="filtro_resp_seg"
        )

    todos = obtener_todos_los_seguimientos()
    lista = [dict(s) for s in todos]

    if filtro_estado != "Todos":
        lista = [s for s in lista if s['estado'] == filtro_estado]
    if filtro_resp != "Todos":
        lista = [s for s in lista if s['responsable'] == filtro_resp]

    st.info(f"📊 **{len(lista)}** seguimientos encontrados.")

    if lista:
        df = pd.DataFrame(lista)
        cols = {
            'id': 'ID',
            'fecha_programada': 'Fecha Programada',
            'cliente_nombre': 'Cliente',
            'celular': 'Celular',
            'motivo': 'Motivo',
            'responsable': 'Responsable',
            'estado': 'Estado',
        }
        df_vis = df[[c for c in cols if c in df.columns]].rename(columns=cols)
        st.dataframe(df_vis, use_container_width=True, hide_index=True)
    else:
        st.warning("No hay seguimientos con los filtros seleccionados.")


def _formulario_nuevo_seguimiento():
    """Formulario para programar un nuevo seguimiento."""

    st.subheader("➕ Programar Nuevo Seguimiento")
    usuario_actual = obtener_usuario_actual()

    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.warning("Primero debe registrar clientes.")
        return

    opciones = {f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
                for c in clientes}

    with st.form("form_nuevo_seg", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            cliente_sel = st.selectbox("Cliente *", list(opciones.keys()))
        with col2:
            fecha_prog = st.date_input("Fecha programada *", value=None, format="DD/MM/YYYY")

        col3, col4 = st.columns(2)
        with col3:
            motivo = st.selectbox("Motivo *", MOTIVOS_SEGUIMIENTO)
        with col4:
            responsable = st.text_input("Responsable *", value=usuario_actual['nombre'])

        estado_ini = st.selectbox("Estado inicial", ESTADOS_SEGUIMIENTO)

        enviado = st.form_submit_button("💾 Programar Seguimiento", use_container_width=True)

    if enviado:
        if not fecha_prog or not responsable:
            st.error("❌ Fecha programada y responsable son obligatorios.")
            return

        id_cliente = opciones[cliente_sel]
        exito, msg = insertar_seguimiento(id_cliente, str(fecha_prog), motivo, responsable, estado_ini)
        if exito:
            st.success(f"✅ {msg}")
        else:
            st.error(f"❌ {msg}")


def _seguimientos_por_cliente():
    """Muestra seguimientos de un cliente específico."""

    st.subheader("🔍 Seguimientos por Cliente")

    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.info("No hay clientes.")
        return

    opciones = {f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
                for c in clientes}
    cliente_sel = st.selectbox("Seleccionar cliente:", list(opciones.keys()), key="sel_cl_seg")
    id_cliente  = opciones[cliente_sel]

    segs = obtener_seguimientos_por_cliente(id_cliente)

    if segs:
        for seg in segs:
            s = dict(seg)
            icono = {"Pendiente": "🟡", "Realizado": "🟢", "Cancelado": "🔴"}.get(s['estado'], "⚪")
            st.markdown(f"""
            <div style='border-left: 3px solid #f59e0b; padding: 0.5rem 1rem;
                         margin: 0.5rem 0; background: rgba(245,158,11,0.05); border-radius: 0 8px 8px 0;'>
                <b>{icono} {s['fecha_programada']}</b> — {s['motivo']}<br>
                <span style='color: #94a3b8;'>Responsable: {s['responsable']} | Estado: {s['estado']}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("Este cliente no tiene seguimientos programados.")
