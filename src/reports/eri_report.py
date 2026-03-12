import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

def mostrar_reporte_eri(stock_teorico_eri):
    """Genera el panel de control y reporte detallado del indicador ERI."""
    
    if not st.session_state.get("escaneos_eri"):
        st.info("No hay datos de escaneo ERI registrados en la sesión actual.")
        return

    st.subheader("Análisis de Exactitud de Registro de Inventario (ERI)")
    
    # 1. Procesamiento de Datos Crudos
    df_escaneos_eri = pd.DataFrame(st.session_state["escaneos_eri"], columns=["clave_escaneada_eri"])
    
    # Consolidación de stock físico
    stock_fisico_eri = (
        df_escaneos_eri["clave_escaneada_eri"]
        .value_counts()
        .reset_index()
    )
    stock_fisico_eri.columns = ["clave_escaneada_eri", "stock_fisico"]

    # Opción desplegable para auditoría (mantiene limpia la interfaz principal)
    with st.expander("Consultar registro bruto de escaneos (Auditoría)"):
        st.write(f"Total de lecturas procesadas: **{len(st.session_state['escaneos_eri'])}**")
        st.dataframe(stock_fisico_eri, use_container_width=True)

    # 2. Cruce de Datos (Teórico vs Físico)
    merged_eri = pd.merge(
        stock_teorico_eri,
        stock_fisico_eri,
        left_on="clave_teorica_eri",
        right_on="clave_escaneada_eri",
        how="outer"
    ).fillna(0)

    # 3. Cálculos de Diferencias y Estado (Optimizado con Numpy)
    merged_eri["diferencia"] = merged_eri["stock_fisico"] - merged_eri["stock_teorico"]

    # Lógica vectorizada para categorización de inventario (Alta eficiencia)
    condiciones = [
        merged_eri["diferencia"] == 0,
        merged_eri["diferencia"] > 0
    ]
    opciones = ["Completo", "Sobrante"]
    merged_eri["estado"] = np.select(condiciones, opciones, default="Faltante")

    # 4. Cálculo de Métricas KPI
    total_items_eri = len(merged_eri)
    items_con_error_eri = len(merged_eri[merged_eri["diferencia"] != 0])
    items_completos = len(merged_eri[merged_eri["estado"] == "Completo"])
    
    exactitud_eri = (1 - (items_con_error_eri / total_items_eri)) * 100 if total_items_eri > 0 else 0

    # 5. Interfaz de Presentación (Layout del Dashboard)
    col_kpi, col_chart = st.columns([1, 1.5])

    with col_kpi:
        st.markdown("#### Indicadores Clave de Rendimiento")
        st.metric("Exactitud ERI (%)", f"{exactitud_eri:.2f}%")
        st.metric("Ítems Conciliados (Completos)", items_completos)
        st.metric("Ítems con Discrepancia", items_con_error_eri)
        
        # Opcional: Mostrar la fórmula para la tesis
        with st.popover("Ver Metodología de Cálculo"):
            st.markdown("La exactitud se calcula mediante la siguiente fórmula estándar:")
            st.latex(r"Exactitud = \left( 1 - \frac{\text{Ítems con Error}}{\text{Total de Ítems}} \right) \times 100")

    with col_chart:
        # Gráfico de Anillo (Donut Chart) - Más moderno y corporativo
        fig_eri = px.pie(
            merged_eri,
            names="estado",
            title="Distribución de Estado de Inventario (ERI)",
            color="estado",
            hole=0.4, # Convierte el pastel en anillo
            color_discrete_map={
                "Completo": "#10b981", # Verde corporativo
                "Faltante": "#ef4444", # Rojo alerta
                "Sobrante": "#f59e0b"  # Ambar/Naranja advertencia
            }
        )
        fig_eri.update_layout(
            template="plotly_white",
            legend_title_text="Estado de Auditoría",
            margin=dict(t=40, b=0, l=0, r=0)
        )
        st.plotly_chart(fig_eri, use_container_width=True, key=f"fig_eri_panel_{st.session_state.get('almacen_actual','NA')}")

    # 6. Tabla de Detalles y Exportación
    st.markdown("#### Detalle de Conciliación de Inventario")
    
    tabla_detalle_eri = merged_eri.rename(columns={
        "clave_teorica_eri": "Clave Producto Referencia",
        "stock_teorico": "Stock Sistema (Teórico)",
        "stock_fisico": "Stock Físico (Contado)",
        "diferencia": "Discrepancia",
        "estado": "Estado de Conteo",
        "UBICACION_NOMBRE": "Ubicaciones Teóricas"
    })
    
    columnas_mostrar = [
        "Clave Producto Referencia", "Stock Sistema (Teórico)", 
        "Stock Físico (Contado)", "Discrepancia", "Estado de Conteo", "Ubicaciones Teóricas"
    ]
    
    st.dataframe(tabla_detalle_eri[columnas_mostrar], use_container_width=True)

    # Botón de exportación real
    csv_eri = tabla_detalle_eri[columnas_mostrar].to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Descargar Reporte ERI (CSV)",
        data=csv_eri,
        file_name=f"reporte_eri_{st.session_state.get('almacen_actual', 'general')}.csv",
        mime="text/csv"
    )

    # 7. Persistencia de Datos Globales
    st.session_state["fig_eri"] = fig_eri
    st.session_state["fig_eri_almacen"] = st.session_state.get("almacen_actual")
    st.session_state["metricas_eri"] = {
        "exactitud": exactitud_eri,
        "ok": items_completos,
        "error": items_con_error_eri
    }
    st.session_state["fig_eri_ready"] = True