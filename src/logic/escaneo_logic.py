import streamlit as st
import pandas as pd
from src.logic.utils import desconcatenar_producto_ref

# 1. Agregamos df_raw a los parámetros
def procesar_escaneo(stock_teorico_eri, df_raw):
    st.subheader("Escaneo Físico ")

    if "escaneos_eri" not in st.session_state:
        st.session_state["escaneos_eri"] = []
    if "escaneos_eru" not in st.session_state:
        st.session_state["escaneos_eru"] = []
    # 2. Nueva variable de sesión para los inválidos
    if "escaneos_invalidos" not in st.session_state:
        st.session_state["escaneos_invalidos"] = []
        
    if "mensaje_escaneo" not in st.session_state:
        st.session_state["mensaje_escaneo"] = ""
    # Variable extra para saber si el mensaje es de éxito o error
    if "tipo_mensaje" not in st.session_state:
        st.session_state["tipo_mensaje"] = "success"

    # 3. Función interna para adivinar el almacén
    def buscar_almacen_real(codigo):
        """Busca en toda la base de datos a qué sede pertenece el código."""
        df_raw["clave_busqueda"] = df_raw["PRODUCTO_CODIGO"].astype(str) + df_raw["REFERENCIA1"].astype(str)
        match = df_raw[df_raw.apply(lambda r: str(r["clave_busqueda"]) in codigo, axis=1)]
        
        if not match.empty:
            return match.iloc[0]["ALMACEN_NOMBRE"]
        else:
            return "Código Inválido / No Registrado"

    def callback_procesar():
        codigo_ingresado = st.session_state.get("codigo_escaneado_form", "").strip()
        if codigo_ingresado:
            clave_producto_ref, ubicacion_escaneada = desconcatenar_producto_ref(
                codigo_ingresado,
                stock_teorico_eri['UBICACION_NOMBRE'].explode().unique(),
                stock_teorico_eri
            )

            if clave_producto_ref and ubicacion_escaneada:
                st.session_state["escaneos_eru"].append(codigo_ingresado)
                st.session_state["mensaje_escaneo"] = f"✅ Escaneado: {codigo_ingresado}"
                st.session_state["tipo_mensaje"] = "success"
                st.session_state["escaneos_eri"].append(clave_producto_ref)
            else:
                # 4. Lógica si no coincide: Buscar almacén y guardar
                almacen_real = buscar_almacen_real(codigo_ingresado)
                
                st.session_state["escaneos_invalidos"].append({
                    "codigo": codigo_ingresado,
                    "sede": almacen_real
                })
                
                st.session_state["mensaje_escaneo"] = f"⚠️ El código {codigo_ingresado} no pertenece a esta sede. Detectado en: {almacen_real}"
                st.session_state["tipo_mensaje"] = "error"
                
            st.session_state["codigo_escaneado_form"] = ""

    # Mostrar mensaje con color dependiendo si es error o éxito
    if st.session_state["mensaje_escaneo"]:
        if st.session_state["tipo_mensaje"] == "error":
            st.error(st.session_state["mensaje_escaneo"])
        else:
            st.success(st.session_state["mensaje_escaneo"])
        st.session_state["mensaje_escaneo"] = ""

    # Formulario (tu diseño original)
    with st.form(key="form_escaneo"):
        st.text_input("Escanee un código de barras", key="codigo_escaneado_form")
        st.form_submit_button("Agregar Escaneo", on_click=callback_procesar)

    # Mostrar un pequeño contador de inválidos debajo del formulario
    if st.session_state["escaneos_invalidos"]:
        st.caption(f"❌ Códigos externos/inválidos en esta sesión: **{len(st.session_state['escaneos_invalidos'])}**")
        
        # --- NUEVO: Generación y descarga de archivo Excel/CSV ---
        # 1. Convertimos la lista de memoria a un DataFrame de Pandas
        df_invalidos = pd.DataFrame(st.session_state["escaneos_invalidos"])
        df_invalidos.columns = ["Código Escaneado", "Sede de Origen (Sistema)"]
        
        # 2. Convertimos a CSV con 'utf-8-sig' para que Excel lea bien las tildes
        csv_invalidos = df_invalidos.to_csv(index=False).encode('utf-8-sig')
        
        # 3. Mostramos el botón de descarga
        st.download_button(
            label="Descargar lista de códigos externos (CSV para Excel)",
            data=csv_invalidos,
            file_name="auditoria_codigos_externos.csv",
            mime="text/csv",
            type="secondary"
        )

    st.divider()

    # Botón limpiar (Limpiando también la nueva lista)
    if st.button("Limpiar Todos los Escaneos"):
        st.session_state["escaneos_eri"].clear()
        st.session_state["escaneos_eru"].clear()
        st.session_state["escaneos_invalidos"].clear()
        st.success("Escaneos limpiados")
        st.rerun() # Fuerza a recargar para limpiar la pantalla visualmente