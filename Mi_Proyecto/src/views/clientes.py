# src/views/clientes.py
# Vista del Módulo de Clientes
# Permite registrar, editar, buscar y eliminar clientes.
# Incluye detección de duplicados usando Búsqueda Binaria.


import streamlit as st
import pandas as pd
from src.database import (
    obtener_todos_los_clientes,
    obtener_cliente_por_id,
    insertar_cliente,
    actualizar_cliente,
    eliminar_cliente,
    registrar_log_actividad,
)
from src.algorithms import verificar_duplicado_dni, busqueda_lineal, busqueda_binaria_por_dni, quicksort
from src.auth import obtener_usuario_actual
from src.views.reportes import _reporte_por_cliente


# Listas de opciones para los campos desplegables
DEPARTAMENTOS = [
    "Lima", "Arequipa", "La Libertad", "Piura", "Cajamarca",
    "Puno", "Junín", "Cusco", "Áncash", "Lambayeque", "Ica",
    "Loreto", "Ucayali", "San Martín", "Callao", "Huánuco",
    "Apurímac", "Ayacucho", "Huancavelica", "Moquegua", "Tacna",
    "Tumbes", "Madre de Dios", "Pasco", "Amazonas",
]

ESTADOS_CLIENTE = ["Activo", "Inactivo"]


def mostrar_clientes():
    """Renderiza el módulo completo de gestión de clientes."""

    st.markdown("## 👥 Gestión de Clientes")
    st.caption("Registre, edite, busque y elimine clientes del sistema.")

    # Pestañas principales del módulo
    tab_lista, tab_registro, tab_editar, tab_reporte = st.tabs([
        "🔍 Buscar Cliente",
        "➕ Registrar Cliente",
        "✏️ Editar / Eliminar",
        "📄 Reporte por Cliente",
    ])

    # PESTAÑA 1: Lista y Búsqueda de Clientes
    with tab_lista:
        _mostrar_lista_clientes()

    # PESTAÑA 2: Formulario de Registro
    with tab_registro:
        _formulario_registro_cliente()

    # PESTAÑA 3: Editar o Eliminar
    with tab_editar:
        _formulario_editar_cliente()

    # PESTAÑA 4: Estado de Cuenta del Cliente (Reporte)
    with tab_reporte:
        _reporte_por_cliente()


def _mostrar_lista_clientes():
    """Lista todos los clientes con filtros de búsqueda."""

    st.subheader("🔍 Buscar y Filtrar Clientes")

    col_busq, col_estado = st.columns([3, 1])

    with col_busq:
        texto_busqueda = st.text_input(
            "Buscar por nombre, apellido o DNI/RUC:",
            placeholder="Ej: Juan Ramírez o 47856123",
            key="buscar_cliente"
        )

    with col_estado:
        filtro_estado = st.selectbox(
            "Estado:", ["Todos", "Activo", "Inactivo"], key="filtro_estado_cl"
        )

    # Obtener todos los clientes de la BD
    clientes = obtener_todos_los_clientes()
    lista_dicts = [dict(c) for c in clientes]

    # Registrar log de auditoría si se inició una búsqueda
    if texto_busqueda:
        try:
            user_actual = obtener_usuario_actual()
            if user_actual:
                registrar_log_actividad(
                    user_actual['usuario'],
                    f"Búsqueda en padrón de clientes con término: '{texto_busqueda}'"
                )
        except Exception:
            pass

    # Aplicar búsqueda lineal o binaria O(log n)
    if texto_busqueda:
        if texto_busqueda.isdigit():
            # Si busca por número, aplicamos Búsqueda Binaria O(log n)
            # Requisito: la lista debe estar ordenada
            lista_ordenada = quicksort(lista_dicts, 'dni_ruc', ascendente=True)
            idx = busqueda_binaria_por_dni(lista_ordenada, texto_busqueda)
            if idx != -1:
                lista_filtrada = [lista_ordenada[idx]]
            else:
                lista_filtrada = []
            st.caption("⚡ *Búsqueda optimizada por documento con Búsqueda Binaria O(log n)*")
        else:
            # Buscar por nombre o apellido usando Búsqueda Lineal O(n)
            por_nombre   = busqueda_lineal(lista_dicts, 'nombres', texto_busqueda)
            por_apellido = busqueda_lineal(lista_dicts, 'apellidos', texto_busqueda)
            
            # Unir resultados sin duplicar
            ids_encontrados = set()
            lista_filtrada  = []
            for c in por_nombre + por_apellido:
                if c['id'] not in ids_encontrados:
                    ids_encontrados.add(c['id'])
                    lista_filtrada.append(c)
            st.caption("🔍 *Búsqueda parcial de texto con Búsqueda Lineal O(n)*")
    else:
        lista_filtrada = lista_dicts

    # Aplicar filtro de estado
    if filtro_estado != "Todos":
        lista_filtrada = [c for c in lista_filtrada if c['estado'] == filtro_estado]

    # Mostrar contador de resultados
    st.info(f"📊 Se encontraron **{len(lista_filtrada)}** clientes.")

    if lista_filtrada:
        # Preparar DataFrame para visualización
        df = pd.DataFrame(lista_filtrada)
        columnas_mostrar = {
            'id': 'ID',
            'dni_ruc': 'DNI/RUC',
            'nombres': 'Nombres',
            'apellidos': 'Apellidos',
            'celular': 'Celular',
            'correo': 'Correo',
            'distrito': 'Distrito',
            'estado': 'Estado',
        }
        # Seleccionar y renombrar columnas para la tabla
        df_vista = df[[k for k in columnas_mostrar if k in df.columns]].rename(columns=columnas_mostrar)
        st.dataframe(df_vista, use_container_width=True, hide_index=True)
    else:
        st.warning("No se encontraron clientes con los criterios ingresados.")


def _formulario_registro_cliente():
    """Formulario para registrar un nuevo cliente con validación de duplicados."""

    st.subheader("➕ Registrar Nuevo Cliente")

    with st.form("form_nuevo_cliente", clear_on_submit=True):
        st.markdown("#### 📄 Datos de Identificación")
        col1, col2, col3 = st.columns(3)

        with col1:
            dni_ruc = st.text_input("DNI / RUC *", placeholder="12345678", max_chars=20)

        with col2:
            nombres = st.text_input("Nombres *", placeholder="Juan Pablo")

        with col3:
            apellidos = st.text_input("Apellidos *", placeholder="Ramírez López")

        col4, col5 = st.columns(2)
        with col4:
            fecha_nac = st.date_input("Fecha de Nacimiento", value=None, format="DD/MM/YYYY")
        with col5:
            empresa_trabajo = st.text_input("Empresa donde trabaja", placeholder="ABC S.A.")

        st.markdown("#### 📍 Dirección")
        col6, col7, col8, col9 = st.columns(4)
        with col6:
            direccion = st.text_input("Dirección", placeholder="Av. Los Olivos 345")
        with col7:
            distrito = st.text_input("Distrito", placeholder="Los Olivos")
        with col8:
            provincia = st.text_input("Provincia", placeholder="Lima")
        with col9:
            departamento = st.selectbox("Departamento", DEPARTAMENTOS)

        st.markdown("#### 📞 Contacto")
        col10, col11, col12, col13 = st.columns(4)
        with col10:
            tel_fijo = st.text_input("Teléfono Fijo", placeholder="01-5234567")
        with col11:
            celular = st.text_input("Celular", placeholder="987654321")
        with col12:
            correo = st.text_input("Correo electrónico", placeholder="cliente@email.com")
        with col13:
            estado = st.selectbox("Estado", ESTADOS_CLIENTE)

        # Botón de envío del formulario
        enviado = st.form_submit_button("💾 Registrar Cliente", use_container_width=True)

    if enviado:
        # Validar campos obligatorios
        if not dni_ruc or not nombres or not apellidos:
            st.error("❌ Los campos DNI/RUC, Nombres y Apellidos son obligatorios.")
            return

        # VERIFICACIÓN DE DUPLICADOS usando QuickSort + Búsqueda Binaria
        todos_los_clientes = [dict(c) for c in obtener_todos_los_clientes()]
        es_duplicado, cliente_dup = verificar_duplicado_dni(todos_los_clientes, dni_ruc)

        if es_duplicado:
            # Mostrar advertencia con datos del cliente duplicado
            st.warning(f"""
            ⚠️ **¡Duplicado Detectado!**

            Ya existe un cliente registrado con el DNI/RUC **{dni_ruc}**:
            - **Nombre:** {cliente_dup['nombres']} {cliente_dup['apellidos']}
            - **Celular:** {cliente_dup['celular']}
            - **Estado:** {cliente_dup['estado']}

            *El cliente no fue registrado.*
            """)
            return

        # Convertir fecha si se ingresó
        fecha_str = str(fecha_nac) if fecha_nac else ""

        # Registrar en la base de datos
        exito, mensaje = insertar_cliente(
            dni_ruc, nombres, apellidos, fecha_str, direccion,
            distrito, provincia, departamento, tel_fijo,
            celular, correo, empresa_trabajo, estado
        )

        if exito:
            st.success(f"✅ {mensaje}")
            st.balloons()
        else:
            st.error(f"❌ {mensaje}")


def _formulario_editar_cliente():
    """Formulario para editar o eliminar un cliente existente."""

    st.subheader("✏️ Editar o Eliminar Cliente")

    # Cargar clientes para el selectbox
    clientes = obtener_todos_los_clientes()
    if not clientes:
        st.info("No hay clientes registrados aún.")
        return

    # Crear mapa de selección: "Nombre - DNI" -> ID
    opciones = {f"{c['nombres']} {c['apellidos']} (DNI: {c['dni_ruc']})": c['id']
                for c in clientes}

    seleccion = st.selectbox("Seleccionar cliente:", list(opciones.keys()))
    id_sel = opciones[seleccion]

    # Obtener datos actuales del cliente
    cliente = dict(obtener_cliente_por_id(id_sel))

    with st.form("form_editar_cliente"):
        st.markdown("#### 📄 Datos de Identificación")
        col1, col2, col3 = st.columns(3)
        with col1:
            nuevo_dni = st.text_input("DNI / RUC *", value=cliente['dni_ruc'])
        with col2:
            nuevo_nom = st.text_input("Nombres *", value=cliente['nombres'])
        with col3:
            nuevo_ape = st.text_input("Apellidos *", value=cliente['apellidos'])

        col4, col5 = st.columns(2)
        with col4:
            nueva_emp = st.text_input("Empresa trabajo", value=cliente.get('empresa_trabajo', ''))
        with col5:
            nuevo_est = st.selectbox("Estado", ESTADOS_CLIENTE,
                                     index=ESTADOS_CLIENTE.index(cliente['estado'])
                                     if cliente['estado'] in ESTADOS_CLIENTE else 0)

        st.markdown("#### 📍 Dirección")
        col6, col7, col8, col9 = st.columns(4)
        with col6:
            nueva_dir = st.text_input("Dirección", value=cliente.get('direccion', ''))
        with col7:
            nuevo_dis = st.text_input("Distrito", value=cliente.get('distrito', ''))
        with col8:
            nueva_pro = st.text_input("Provincia", value=cliente.get('provincia', ''))
        with col9:
            idx_dep = DEPARTAMENTOS.index(cliente['departamento']) if cliente.get('departamento') in DEPARTAMENTOS else 0
            nuevo_dep = st.selectbox("Departamento", DEPARTAMENTOS, index=idx_dep)

        st.markdown("#### 📞 Contacto")
        col10, col11, col12 = st.columns(3)
        with col10:
            nuevo_tel = st.text_input("Teléfono Fijo", value=cliente.get('telefono_fijo', ''))
        with col11:
            nuevo_cel = st.text_input("Celular", value=cliente.get('celular', ''))
        with col12:
            nuevo_cor = st.text_input("Correo", value=cliente.get('correo', ''))

        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            actualizar = st.form_submit_button("💾 Guardar Cambios", use_container_width=True)
        with col_btn2:
            eliminar = st.form_submit_button("🗑️ Eliminar Cliente", use_container_width=True,
                                             type="secondary")

    if actualizar:
        if not nuevo_dni or not nuevo_nom or not nuevo_ape:
            st.error("❌ DNI/RUC, Nombres y Apellidos son obligatorios.")
            return

        # Verificar duplicado excluyendo el cliente actual
        todos = [dict(c) for c in obtener_todos_los_clientes()]
        es_dup, cliente_dup = verificar_duplicado_dni(todos, nuevo_dni, id_excluir=id_sel)
        if es_dup:
            st.warning(f"⚠️ El DNI/RUC **{nuevo_dni}** ya está asignado a otro cliente: "
                       f"{cliente_dup['nombres']} {cliente_dup['apellidos']}")
            return

        exito, msg = actualizar_cliente(
            id_sel, nuevo_dni, nuevo_nom, nuevo_ape,
            cliente.get('fecha_nacimiento', ''),
            nueva_dir, nuevo_dis, nueva_pro, nuevo_dep,
            nuevo_tel, nuevo_cel, nuevo_cor, nueva_emp, nuevo_est
        )
        if exito:
            st.success(f"✅ {msg}")
        else:
            st.error(f"❌ {msg}")

    if eliminar:
        exito, msg = eliminar_cliente(id_sel)
        if exito:
            st.success(f"✅ {msg}")
            st.rerun()
        else:
            st.error(f"❌ {msg}")
