import streamlit as st
import pandas as pd

def configurar_pagina():
    st.set_page_config(page_title="Sistema ERI & ERU - Control de Inventario", layout="wide")
    st.title("Sistema ERI & ERU")
    st.markdown("### Módulo de Exactitud de Registro de Inventario y Ubicación")
    st.divider()

def limpiar_datos_almacen():
    """Ejecuta la limpieza de variables de sesión al cambiar de almacén."""
    st.session_state["escaneos_eri"] = []
    st.session_state["escaneos_eru"] = []
    
    st.session_state.pop("fig_eri", None)
    st.session_state.pop("fig_eru", None)
    
    st.session_state["mensaje_escaneo"] = ""
    
    # Notificación sutil y profesional
    st.toast("El entorno de trabajo ha sido reiniciado por cambio de almacén.")

def seleccionar_almacen(df_raw):
    # 1. Normalización de datos
    df_raw.columns = df_raw.columns.str.strip().str.upper()

    required_cols = ["ALMACEN_NOMBRE", "PRODUCTO_CODIGO", "REFERENCIA1", "STOCK_REFERENCIAUBICACION", "UBICACION_NOMBRE"]
    missing_cols = [col for col in required_cols if col not in df_raw.columns]

    if missing_cols:
        st.error(f"Error de validación: Faltan las siguientes columnas requeridas: {', '.join(missing_cols)}.")
        with st.expander("Consultar columnas disponibles en el origen de datos"):
            st.write(list(df_raw.columns))
        st.stop()

    # 2. Configuración de la Interfaz de Selección
    almacenes = sorted(df_raw["ALMACEN_NOMBRE"].dropna().unique())
    
    # Distribución de layout para un aspecto de dashboard corporativo
    col_selector, col_metrica = st.columns([2, 1])
    
    with col_selector:
        almacen_seleccionado = st.selectbox(
            "Seleccione un Almacén", 
            options=almacenes,
            key="almacen_actual", 
            on_change=limpiar_datos_almacen
        )

    # 3. Procesamiento de datos
    df_filtrado = df_raw[df_raw["ALMACEN_NOMBRE"] == almacen_seleccionado].copy()

    # Creación de identificadores únicos
    df_filtrado["clave_teorica_eri"] = df_filtrado["PRODUCTO_CODIGO"].astype(str) + df_filtrado["REFERENCIA1"].astype(str)
    df_filtrado["clave_teorica_eru"] = df_filtrado["clave_teorica_eri"] + df_filtrado["UBICACION_NOMBRE"].astype(str)

    # Cálculo de stock teórico
    stock_teorico_eri = (
        df_filtrado.groupby("clave_teorica_eri")["STOCK_REFERENCIAUBICACION"]
        .sum().round(3).reset_index()
        .rename(columns={"STOCK_REFERENCIAUBICACION": "stock_teorico"})
    )

    ubicaciones_por_eri = (
        df_filtrado.groupby("clave_teorica_eri")["UBICACION_NOMBRE"]
        .apply(lambda x: list(x.unique())).reset_index()
    )
    stock_teorico_eri = stock_teorico_eri.merge(ubicaciones_por_eri, on="clave_teorica_eri", how="left")

    # 4. Indicadores de Rendimiento (Métricas KPI)
    with col_metrica:
        st.metric(label="Total de Ítems Teóricos", value=f"{len(stock_teorico_eri):,}")

    return almacen_seleccionado, df_filtrado, stock_teorico_eri