# 💼 Sistema de Gestión de Cobranza — Solicont

Sistema de gestión de cobranza desarrollado en **Python + Streamlit + SQLite** para la empresa **Solicont**.

---

## 🚀 Cómo ejecutar el sistema

### 1. Asegúrate de estar en la carpeta del proyecto:
```
d:\proyecto Programacion\Mi proyecto
```

### 2. Activar el entorno virtual:
```bash
.venv\Scripts\activate
```

### 3. Ejecutar la aplicación:
```bash
streamlit run main.py
```

Se abrirá automáticamente en tu navegador en: `http://localhost:8501`

---

## 🔑 Cuentas de Prueba

| Usuario   | Contraseña  | Rol           |
|-----------|-------------|---------------|
| `admin`   | `admin123`  | Administrador |
| `atorres` | `gestor123` | Gestor        |
| `lquispe` | `gestor123` | Supervisor    |

---

## 📦 Módulos del Sistema

| Módulo             | Descripción                                              |
|--------------------|----------------------------------------------------------|
| Dashboard          | Panel de KPIs, gráficos de recuperación y seguimientos   |
| Clientes           | CRUD completo + detección de duplicados (Búsqueda Binaria)|
| Deudas             | Registro y gestión de deudas por cliente                 |
| Cobranzas          | Registro de llamadas, WhatsApp, correos y SMS            |
| Compromisos de Pago| Promesas de pago y control de cumplimiento               |
| Seguimientos       | Programación de contactos futuros                        |
| Pagos              | Registro de pagos con actualización automática de saldo  |
| Reportes           | Gráficos de recuperación, morosos y productividad        |
| Administración     | Gestión de usuarios y empresas acreedoras                |

---

## 🗂️ Estructura de Archivos

```
Mi proyecto/
├── main.py                    # Punto de entrada principal
├── requirements.txt           # Dependencias del proyecto
├── solicont.db                # Base de datos SQLite (se crea automáticamente)
└── src/
    ├── database.py            # Conexión SQLite y funciones CRUD
    ├── auth.py                # Autenticación y gestión de sesiones
    ├── algorithms.py          # QuickSort, MergeSort, Búsqueda Binaria
    ├── data_structures.py     # Arreglos Paralelos y Estructuras Combinadas
    └── views/
        ├── dashboard.py       # Vista del panel de control
        ├── clientes.py        # Vista de gestión de clientes
        ├── deudas.py          # Vista de gestión de deudas
        ├── cobranzas.py       # Vista de gestiones de cobranza
        ├── compromisos.py     # Vista de compromisos de pago
        ├── seguimientos.py    # Vista de seguimientos
        ├── pagos.py           # Vista de pagos
        ├── reportes.py        # Vista de reportes
        └── admin.py           # Vista de administración
```

---

## 🎓 Conceptos Académicos Implementados

### 1. Algoritmos de Ordenamiento (src/algorithms.py)
- **QuickSort**: Ordena clientes morosos por monto de deuda
- **MergeSort**: Ordena compromisos de pago por fecha (estable)
- **Bubble Sort**: Implementado en la clase de Arreglos Paralelos

### 2. Algoritmos de Búsqueda (src/algorithms.py)
- **Búsqueda Binaria**: Detecta clientes duplicados por DNI/RUC
- **Búsqueda Lineal**: Búsqueda por nombre o celular sin necesidad de orden

### 3. Arreglos Paralelos (src/data_structures.py)
- Clase `ArreglosParalelosClientes` con múltiples arreglos alineados por índice
- Intercambio atómico en todos los arreglos al ordenar

### 4. Estructuras Combinadas (src/data_structures.py)
- Diccionario de listas de diccionarios (deudas por cliente)
- Lista de tuplas inmutables (tabla de gestores)
- Diccionario de contadores (resultados de gestiones)

### 5. Reutilización de Funciones (src/database.py)
- Funciones CRUD parametrizadas para cada entidad
- Funciones de estadísticas para el dashboard

---

## 🗄️ Base de Datos (3FN - SQLite)

- `usuarios` — Personal del sistema
- `empresas_acreedoras` — Empresas que entregan carteras
- `clientes` — Deudores registrados
- `deudas` — Deudas asignadas a clientes
- `gestiones_cobranza` — Historial de contactos
- `compromisos_pago` — Promesas de pago
- `pagos` — Pagos realizados
- `seguimientos` — Programación de contactos futuros
