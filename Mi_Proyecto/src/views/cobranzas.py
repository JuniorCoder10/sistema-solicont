# src/views/cobranzas.py
# Vista del Módulo de Gestiones de Cobranza
# Permite registrar llamadas, WhatsApp, correos y SMS,
# y genera automáticamente compromisos si el resultado es"Promesa de pago".

import streamlit as st
import pandas as pd
from datetime import date, datetime
from src.database import (
    obtener_todos_los_clientes,
    obtener_todas_las_gestiones,
    obtener_gestiones_por_cliente,
    insertar_gestion,
    insertar_compromiso,
)
from src.auth import obtener_usuario_actual

# Opciones de medios de contacto y resultados
MEDIOS_CONTACTO = ["Llamada", "WhatsApp", "SMS", "Correo electrónico", "Visita personal"]

RESULTADOS_GESTION = [
    "No contesta",
    "Número equivocado",
    "Promesa de pago",
    "Pago realizado",
    "Rechaza deuda",
    "Requiere seguimiento",
    "Buzón de voz",
    "Número no disponible",
    "Acuerdo de pago",
]


def mostrar_cobranzas():
    """Renderiza el módulo completo de gestiones de cobranza."""

    st.markdown("## 📞 Gestiones de Cobranza")
    st.caption("Registre cada contacto realizado con los clientes y su resultado.")

    tab_registrar, tab_historial, tab_cliente = st.tabs([
        "📝 Registrar Gestión",
        "📋 Historial General",
        "🔍 Historial por Cliente",
    ])

    with tab_registrar:
        _formulario_registrar_gestion()

    with tab_historial:
        _listar_todas_gestiones()

    with tab_cliente:
        _gestiones_por_cliente()


def _formulario_registrar_gestion():
    """Formulario para registrar una nueva gestión de cobranza."""

    st.subheader("📝 Nueva Gestión de Cobranza")

    usuario_actual = obtener_usuario_actual()

    # Cargar clientes activos para el selector
    clientes = obtener_todos_los_clientes()
    clientes_activos = [c for c in clientes if c['estado'] == 'Activo']

    if not clientes_activos:
        st.warning("No hay clientes activos para gestionar.")
        return

    opciones_clientes = {
        f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
        for c in clientes_activos
    }

    with st.form("form_nueva_gestion", clear_on_submit=True):
        st.markdown("#### 👤 Selección de Cliente")
        cliente_sel = st.selectbox("Cliente *", list(opciones_clientes.keys()))

        st.markdown("#### 📋 Datos del Contacto")
        col1, col2, col3 = st.columns(3)

        with col1:
            fecha_gestion = st.date_input("Fecha *", value=date.today(), format="DD/MM/YYYY")

        with col2:
            hora_gestion = st.time_input("Hora *", value=datetime.now().time())

        with col3:
            # El gestor por defecto es el usuario logueado
            gestor = st.text_input("Gestor *", value=usuario_actual['nombre'])

        col4, col5 = st.columns(2)
        with col4:
            medio = st.selectbox("Medio de contacto *", MEDIOS_CONTACTO)
        with col5:
            resultado = st.selectbox("Resultado del contacto *", RESULTADOS_GESTION)

        observaciones = st.text_area(
            "Observaciones",
            placeholder="Detalles adicionales del contacto, acuerdos verbales, etc.",
            height=100,
        )

        # Si el resultado es "Promesa de pago", mostrar campos adicionales
        st.markdown("#### 💬 Compromiso de Pago (si aplica)")
        st.caption("Si el resultado es 'Promesa de pago', complete los campos siguientes:")

        col6, col7 = st.columns(2)
        with col6:
            monto_prometido = st.number_input(
                "Monto prometido (S/)", min_value=0.0, step=0.01, format="%.2f"
            )
        with col7:
            fecha_prometida = st.date_input(
                "Fecha prometida de pago", value=None, format="DD/MM/YYYY"
            )

        enviado = st.form_submit_button("💾 Registrar Gestión", use_container_width=True)

    if enviado:
        if not cliente_sel or not gestor:
            st.error("❌ Seleccione un cliente y verifique el nombre del gestor.")
            return

        id_cliente  = opciones_clientes[cliente_sel]
        fecha_str   = str(fecha_gestion)
        hora_str    = str(hora_gestion)

        # Registrar la gestión en la base de datos
        id_gestion = insertar_gestion(
            id_cliente, fecha_str, hora_str,
            gestor, medio, resultado, observaciones
        )

        st.success(f"✅ Gestión registrada correctamente (ID: {id_gestion})")

        # Si el resultado es "Promesa de pago" y hay datos del compromiso, registrarlo
        if resultado == "Promesa de pago" and monto_prometido > 0 and fecha_prometida:
            exito_comp, msg_comp = insertar_compromiso(
                id_cliente=id_cliente,
                id_gestion=id_gestion,
                fecha_compromiso=fecha_str,
                monto_prometido=monto_prometido,
                fecha_prometida=str(fecha_prometida),
                estado="Pendiente",
            )
            if exito_comp:
                st.info(f"🤝 {msg_comp} — S/ {monto_prometido:,.2f} para el {fecha_prometida}")
            else:
                st.warning(f"⚠️ Gestión registrada pero hubo un problema con el compromiso: {msg_comp}")


def _listar_todas_gestiones():
    """Muestra el historial completo de gestiones con filtros."""

    st.subheader("📋 Historial General de Gestiones")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        filtro_medio = st.selectbox(
            "Medio:", ["Todos"] + MEDIOS_CONTACTO, key="filtro_medio_gest"
        )
    with col_f2:
        filtro_resultado = st.selectbox(
            "Resultado:", ["Todos"] + RESULTADOS_GESTION, key="filtro_res_gest"
        )

    gestiones = obtener_todas_las_gestiones()
    lista = [dict(g) for g in gestiones]

    # Aplicar filtros
    if filtro_medio != "Todos":
        lista = [g for g in lista if g['medio_contacto'] == filtro_medio]
    if filtro_resultado != "Todos":
        lista = [g for g in lista if g['resultado'] == filtro_resultado]

    st.info(f"📊 **{len(lista)}** gestiones encontradas.")

    if lista:
        df = pd.DataFrame(lista)
        cols = {
            'id': 'ID',
            'fecha': 'Fecha',
            'hora': 'Hora',
            'cliente_nombre': 'Cliente',
            'dni_ruc': 'DNI/RUC',
            'gestor': 'Gestor',
            'medio_contacto': 'Medio',
            'resultado': 'Resultado',
            'observaciones': 'Observaciones',
        }
        df_vis = df[[c for c in cols if c in df.columns]].rename(columns=cols)
        st.dataframe(df_vis, use_container_width=True, hide_index=True)
    else:
        st.warning("No hay gestiones con los filtros seleccionados.")


def _gestiones_por_cliente():
    """Muestra el historial de gestiones de un cliente específico."""

    st.subheader("🔍 Historial por Cliente")

    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.info("No hay clientes registrados.")
        return

    opciones = {f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
                for c in clientes}
    cliente_sel = st.selectbox("Seleccionar cliente:", list(opciones.keys()), key="sel_cl_gest")
    id_cliente  = opciones[cliente_sel]

    gestiones = obtener_gestiones_por_cliente(id_cliente)

    if gestiones:
        st.success(f"📞 **{len(gestiones)}** gestiones registradas para este cliente.")

        # Mostrar timeline de gestiones
        for gestion in gestiones:
            g = dict(gestion)
            icono = {"Llamada": "📱", "WhatsApp": "💬", "SMS": "📩",
                     "Correo electrónico": "📧", "Visita personal": "🚪"}.get(g['medio_contacto'], "📋")
            color = {"Promesa de pago": "success", "Pago realizado": "success",
                     "No contesta": "warning", "Rechaza deuda": "error"}.get(g['resultado'], "info")

            with st.container():
                st.markdown(f"""
                <div style='border-left: 3px solid #6366f1; padding: 0.5rem 1rem;
                             margin: 0.5rem 0; background: rgba(99,102,241,0.05);
                             border-radius: 0 8px 8px 0;'>
                    <b>{icono} {g['fecha']} {g['hora']}</b> — {g['gestor']}<br>
                    <span style='color: #94a3b8;'>Medio: {g['medio_contacto']} |
                    Resultado: <b>{g['resultado']}</b></span><br>
                    <small>{g.get('observaciones', '')}</small>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.info("No hay gestiones registradas para este cliente.")
