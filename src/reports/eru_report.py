import streamlit as st
import pandas as pd
import plotly.express as px
from src.logic.utils import desconcatenar_producto_ref

def mostrar_reporte_eru(stock_teorico_eri):
    """Genera el panel de control y reporte detallado del indicador ERU."""
    
    if not st.session_state.get("escaneos_eru"):
        st.info("No hay datos de escaneo ERU registrados en la sesión actual.")
        return

    st.subheader("Análisis de Exactitud de Registro de Ubicación (ERU)")

    # 1. Procesamiento Inicial
    df_escaneos_eru = pd.DataFrame(st.session_state["escaneos_eru"], columns=["clave_escaneada_eru"])

    with st.expander("Consultar registro bruto de escaneos (Auditoría)"):
        st.write(f"Total de lecturas procesadas: **{len(st.session_state['escaneos_eru'])}**")
        stock_fisico_eru = df_escaneos_eru["clave_escaneada_eru"].value_counts().reset_index()
        stock_fisico_eru.columns = ["clave_escaneada_eru", "frecuencia_escaneo"]
        st.dataframe(stock_fisico_eru, use_container_width=True)

    # 2. Desconcatenación y Transformación de Datos
    df_temp = df_escaneos_eru.copy()
    df_temp[["clave_producto_ref_eru", "ubicacion_escaneada"]] = df_temp.apply(
        lambda row: pd.Series(
            desconcatenar_producto_ref(
                row["clave_escaneada_eru"],
                stock_teorico_eri["UBICACION_NOMBRE"].explode().unique(),
                stock_teorico_eri
            )
        ),
        axis=1
    )

    # 3. Mapeo de Ubicaciones Teóricas
    ubicaciones_por_clave_eru = (
        stock_teorico_eri.groupby("clave_teorica_eri")["UBICACION_NOMBRE"]
        .apply(list)
        .reset_index()
    )
    ubicaciones_por_clave_eru.rename(columns={"clave_teorica_eri": "clave_producto_ref_eru"}, inplace=True)

    merged_eru_temp = df_temp.merge(
        ubicaciones_por_clave_eru,
        on="clave_producto_ref_eru",
        how="left"
    )

    # 4. Lógica de Evaluación de Ubicaciones
    def normalizar_ubicacion(u):
        """Estandariza strings de ubicación para comparaciones exactas."""
        if isinstance(u, list):
            u = " ".join(map(str, u))
        if pd.isna(u):
            return ""
        return str(u).strip().replace(" ", "").replace("_", "").upper()

    def evaluar_estado_ubicacion(row):
        """Compara la ubicación escaneada contra las teóricas del sistema."""
        if pd.isna(row["clave_producto_ref_eru"]) or pd.isna(row["ubicacion_escaneada"]):
            return "Código Escaneado Inválido"

        ubicaciones_teoricas = row["UBICACION_NOMBRE"]
        if not isinstance(ubicaciones_teoricas, list):
            return "Producto/Referencia No Encontrado"

        # Aplanar y normalizar
        ubicaciones_planas = [
            item for sublist in ubicaciones_teoricas 
            for item in (sublist if isinstance(sublist, list) else [sublist])
        ]
        
        ubicaciones_teoricas_limpias = [normalizar_ubicacion(u) for u in ubicaciones_planas]
        ubicacion_escaneada_limpia = normalizar_ubicacion(row["ubicacion_escaneada"])

        if ubicacion_escaneada_limpia in ubicaciones_teoricas_limpias:
            return "Ubicación Correcta"
        return "Ubicación Incorrecta"

    merged_eru_temp["estado_ubicacion"] = merged_eru_temp.apply(evaluar_estado_ubicacion, axis=1)

    # 5. Cálculo de Métricas (KPIs)
    conteo_estado_eru = merged_eru_temp["estado_ubicacion"].value_counts()
    total_escaneos_eru = len(merged_eru_temp)
    
    items_ubicacion_correcta = conteo_estado_eru.get("Ubicación Correcta", 0)
    # Agrupamos todos los errores en una sola métrica para el KPI
    items_ubicacion_incorrecta = total_escaneos_eru - items_ubicacion_correcta
    
    exactitud_eru = (items_ubicacion_correcta / total_escaneos_eru) * 100 if total_escaneos_eru > 0 else 0

    # 6. Interfaz de Presentación (Dashboard Layout)
    col_kpi, col_chart = st.columns([1, 1.5])

    with col_kpi:
        st.markdown("#### Indicadores Clave de Rendimiento")
        st.metric("Exactitud ERU (%)", f"{exactitud_eru:.2f}%")
        st.metric("Ubicaciones Validadas", items_ubicacion_correcta)
        st.metric("Desviaciones de Ubicación", items_ubicacion_incorrecta)
        
        with st.popover("Ver Metodología de Cálculo"):
            st.markdown("La exactitud de ubicación se calcula bajo el siguiente esquema:")
            st.latex(r"Exactitud = \left( \frac{\text{Ubicaciones Correctas}}{\text{Total de Muestras Evaluadas}} \right) \times 100")

    with col_chart:
        # Gráfico de Anillo
        df_pie_eru = pd.DataFrame({
            "estado": conteo_estado_eru.index,
            "cantidad": conteo_estado_eru.values
        })

        fig_eru = px.pie(
            df_pie_eru,
            names="estado",
            values="cantidad",
            title="Distribución de Estado de Ubicación (ERU)",
            hole=0.4,
            color="estado",
            color_discrete_map={
                "Ubicación Correcta": "#10b981",                # Verde corporativo
                "Ubicación Incorrecta": "#ef4444",               # Rojo alerta
                "Código Escaneado Inválido": "#6b7280",          # Gris neutro
                "Producto/Referencia No Encontrado": "#f59e0b"   # Naranja advertencia
            }
        )
        fig_eru.update_layout(
            template="plotly_white",
            legend_title_text="Estado de Auditoría",
            margin=dict(t=40, b=0, l=0, r=0)
        )
        st.plotly_chart(fig_eru, use_container_width=True, key=f"fig_eru_panel_{st.session_state.get('almacen_actual','NA')}")

    # 7. Tabla Detallada y Exportación
    st.markdown("#### Detalle de Trazabilidad de Ubicaciones")
    
    tabla_detalle_eru = merged_eru_temp.rename(columns={
        "clave_escaneada_eru": "Código Crudo Escaneado",
        "clave_producto_ref_eru": "Producto/Ref Identificado",
        "ubicacion_escaneada": "Ubicación Física Leída",
        "UBICACION_NOMBRE": "Ubicaciones en Sistema",
        "estado_ubicacion": "Estado Final"
    })

    columnas_mostrar_eru = [
        "Código Crudo Escaneado", "Producto/Ref Identificado", 
        "Ubicación Física Leída", "Ubicaciones en Sistema", "Estado Final"
    ]

    st.dataframe(tabla_detalle_eru[columnas_mostrar_eru], use_container_width=True)

    # Habilitar descarga
    csv_eru = tabla_detalle_eru[columnas_mostrar_eru].to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Descargar Reporte ERU (CSV)",
        data=csv_eru,
        file_name=f"reporte_eru_{st.session_state.get('almacen_actual', 'general')}.csv",
        mime="text/csv"
    )

    # 8. Variables de Sesión para Integración Final
    st.session_state["fig_eru"] = fig_eru
    st.session_state["fig_eru_almacen"] = st.session_state.get("almacen_actual")
    st.session_state["metricas_eru"] = {
        "exactitud": exactitud_eru,
        "ok": items_ubicacion_correcta,
        "error": items_ubicacion_incorrecta
    }
    st.session_state["fig_eru_ready"] = True