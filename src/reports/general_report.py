import streamlit as st
from io import BytesIO
import numpy as np # Necesario para los cálculos de los nuevos gráficos
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Table, TableStyle, Image, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# =====================================================
# 📊 Función auxiliar MEJORADA: Gráfico de Anillo de BI
# =====================================================
def generar_grafico_pastel_estilizado(titulo, datos_ok, datos_error):
    """Genera un gráfico de anillo estático estilizado y legible para el PDF corporativo."""
    
    # 1. Preparación de datos y estética
    # Aumentamos figsize para acomodar etiquetas externas y reducir padding
    fig, ax = plt.subplots(figsize=(6, 4)) 
    
    nombres = ['Validados', 'Discrepancias']
    valores = [datos_ok, datos_error]
    
    # Colores corporativos consistentes y nítidos
    colores = ['#10b981', '#ef4444'] 
    
    total = sum(valores)

    # 2. Manejo de caso sin datos (auditado 0 ítems)
    if total == 0:
        wedges, texts = ax.pie([1], startangle=90, colors=['#f1f5f9'], 
                                 wedgeprops=dict(width=0.3, edgecolor='white', linewidth=3))
        # KPI central para 0 datos
        ax.text(0, 0, '0', ha='center', va='center', fontsize=24, weight='bold', color="#1e293b")
        ax.text(0, -0.25, f"Auditados", ha='center', va='center', fontsize=12, color="#475569")
    
    # 3. Creación del gráfico avanzado
    else:
        # 3a. Dibujar el anillo base
        # Reducimos 'width' a 0.3 para una dona más elegante
        wedges, texts = ax.pie(
            valores,
            startangle=90,
            colors=colores,
            wedgeprops=dict(width=0.3, edgecolor='white', linewidth=3), 
            textprops={'color': "black", 'fontsize': 10}
        )

        # 3b. Añadir métricas centrales (The thesis 'pop')
        exactitud = (datos_ok / total) * 100 if total > 0 else 0
        
        # Total en grande
        ax.text(0, 0, f"{total:,}", ha='center', va='center', fontsize=22, weight='bold', color="#1e293b")
        # Texto debajo
        if titulo.startswith("Detalle ERI"):
            label_text = f"{exactitud:.1f}% ERI"
        else:
            label_text = f"{exactitud:.1f}% ERU"
            
        ax.text(0, -0.25, label_text, ha='center', va='center', fontsize=12, weight='bold', color="#0f172a")
        # Subtexto
        ax.text(0, 0.25, f"Ítems Auditados", ha='center', va='center', fontsize=10, color="#64748b")

        # 3c. Manejo de etiquetas inteligentes con líneas de conexión (Annotations)
        bbox_props = dict(boxstyle="square,pad=0.3", fc="w", ec="#cbd5e1", lw=0.72)
        kw = dict(arrowprops=dict(arrowstyle="-"),
                  bbox=bbox_props, zorder=0, va="center")

        for i, p in enumerate(valores):
            if p > 0: # Solo etiquetar si hay datos
                ang = (wedges[i].theta2 - wedges[i].theta1)/2. + wedges[i].theta1
                y = np.sin(np.deg2rad(ang))
                x = np.cos(np.deg2rad(ang))
                
                horizontalalignment = {-1: "right", 1: "left"}[int(np.sign(x))]
                connectionstyle = f"angle,angleA=0,angleB={ang}"
                kw["arrowprops"].update({"connectionstyle": connectionstyle, "color": colores[i]})
                
                # Texto de etiqueta: [N° Absoluto] ([Porcentaje]%)
                annotation_text = f"{nombres[i]}\n{p:,} ({(p/total)*100:.1f}%)"
                
                # Matplotlib annotation avanzada
                ax.annotate(annotation_text, xy=(x, y), xytext=(1.35*np.sign(x), 1.4*y),
                            horizontalalignment=horizontalalignment, **kw, fontsize=9, color="#1e293b")

    # 4. Formateo global y exportación
    ax.set_title(titulo, fontsize=14, fontweight='bold', color="#0f172a", pad=25)
    ax.axis('equal')  # Asegura que sea un círculo perfecto
    plt.tight_layout()

    buf = BytesIO()
    # Aumentamos DPI a 300 para impresión ultra nítida, sin comprimir
    plt.savefig(buf, format="png", dpi=300, bbox_inches='tight', transparent=False)
    plt.close(fig)
    buf.seek(0)
    return buf


# =====================================================
# 🧾 Función principal: Interfaz Streamlit
# =====================================================
def mostrar_reporte_general():
    """Muestra el resumen ejecutivo interactivo y gestiona la exportación PDF."""
    st.divider()
    st.markdown("### Informe Ejecutivo de Auditoría (ERI & ERU)")

    # === Extracción de Estado Global ===
    almacen_actual = st.session_state.get("almacen_actual", "Sin definir")
    met_eri = st.session_state.get("metricas_eri", {})
    met_eru = st.session_state.get("metricas_eru", {})
    fig_eri = st.session_state.get("fig_eri")
    fig_eru = st.session_state.get("fig_eru")
    
    # 🌟 NUEVO: Extraemos la lista de inválidos
    escaneos_invalidos = st.session_state.get("escaneos_invalidos", [])

    if not met_eri and not met_eru:
        st.info(f"El almacén seleccionado ({almacen_actual}) aún no cuenta con métricas procesadas para generar un informe.")
        return

    st.caption(f"**Centro de Distribución / Almacén:** {almacen_actual} | **Fecha de Corte:** {datetime.now().strftime('%d/%m/%Y - %H:%M:%S')}")

    # =====================================================
    # Resumen de Indicadores Clave (KPIs)
    # =====================================================
    st.markdown("#### Resumen de Indicadores Clave")
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Indicador ERI (Registro de Inventario)**")
        if met_eri:
            col_a, col_b, col_c = st.columns(3)
            col_a.metric("Exactitud Global", f"{met_eri.get('exactitud', 0):.2f}%")
            col_b.metric("Ítems Validados", met_eri.get("ok", 0))
            col_c.metric("Discrepancias", met_eri.get("error", 0))
        else:
            st.markdown("*Pendiente de auditoría.*")
            
    with col2:
        st.markdown("**Indicador ERU (Registro de Ubicación)**")
        if met_eru:
            col_x, col_y, col_z = st.columns(3)
            col_x.metric("Exactitud Global", f"{met_eru.get('exactitud', 0):.2f}%")
            col_y.metric("Ubic. Validadas", met_eru.get("ok", 0))
            col_z.metric("Desviaciones", met_eru.get("error", 0))
        else:
            st.markdown("*Pendiente de auditoría.*")

    st.divider()

    # =====================================================
    # Paneles de Análisis y Observaciones
    # =====================================================
    col_chart_eri, col_chart_eru = st.columns(2)

    with col_chart_eri:
        st.markdown("#### Análisis de Inventario (ERI)")
        if fig_eri:
            try:
                st.plotly_chart(fig_eri, use_container_width=True, config={"displaylogo": False}, key="plot_eri_global")
            except Exception:
                st.error("Error de renderizado gráfico.")
        else:
            st.markdown("*Gráfico no disponible.*")
            
        sugerencia_eri = st.text_area(
            "Observaciones del Auditor (ERI):",
            key=f"sugerencia_eri_{almacen_actual}",
            height=120,
            placeholder="Ingrese hallazgos, justificaciones de faltantes/sobrantes o planes de acción recomendados..."
        )

    with col_chart_eru:
        st.markdown("#### Análisis de Ubicaciones (ERU)")
        if fig_eru:
            try:
                st.plotly_chart(fig_eru, use_container_width=True, config={"displaylogo": False}, key="plot_eru_global")
            except Exception:
                st.error("Error de renderizado gráfico.")
        else:
            st.markdown("*Gráfico no disponible.*")
            
        sugerencia_eru = st.text_area(
            "Observaciones del Auditor (ERU):",
            key=f"sugerencia_eru_{almacen_actual}",
            height=120,
            placeholder="Ingrese comentarios sobre productos mal ubicados, errores de etiquetado o de sistema..."
        )

    st.divider()

    # =====================================================
    # Generación y Exportación de PDF
    # =====================================================
    col_btn, col_blank = st.columns([1, 2])
    with col_btn:
        st.markdown("#### Exportación de Documento Final")
        if st.button("Generar Informe Ejecutivo (PDF)", type="primary", use_container_width=True):
            with st.spinner("Compilando documento..."):
                pdf_buffer = generar_pdf(
                    almacen_actual=almacen_actual,
                    met_eri=met_eri,
                    met_eru=met_eru,
                    sugerencia_eri=sugerencia_eri,
                    sugerencia_eru=sugerencia_eru,
                    escaneos_invalidos=escaneos_invalidos # 🌟 NUEVO: Pasamos los inválidos a la función
                )

            st.success("Documento compilado exitosamente.")
            st.download_button(
                label="Descargar Informe Seguro (PDF)",
                data=pdf_buffer.getvalue(),
                file_name=f"Informe_Auditoria_{almacen_actual}_{datetime.now().strftime('%Y%m%d')}.pdf",
                mime="application/pdf",
                use_container_width=True
            )


# =====================================================
# Motor Interno de Generación PDF (ReportLab)
# =====================================================
# 🌟 NUEVO: Agregado el parámetro escaneos_invalidos
def generar_pdf(almacen_actual, met_eri, met_eru, sugerencia_eri, sugerencia_eru, escaneos_invalidos):
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    
    # Estilos Corporativos Personalizados
    styles.add(ParagraphStyle(name="DocTitle", parent=styles["Title"], alignment=1, fontSize=18, fontName="Helvetica-Bold", textColor=colors.HexColor("#0f172a"), spaceAfter=20))
    styles.add(ParagraphStyle(name="SubSection", parent=styles["Heading2"], fontSize=12, fontName="Helvetica-Bold", textColor=colors.HexColor("#1e293b"), spaceBefore=15, spaceAfter=10))
    styles.add(ParagraphStyle(name="NormalText", parent=styles["Normal"], fontSize=10, fontName="Helvetica", textColor=colors.HexColor("#334155"), leading=14))
    styles.add(ParagraphStyle(name="Metadata", parent=styles["Normal"], fontSize=9, fontName="Helvetica-Oblique", textColor=colors.HexColor("#64748b")))
    styles.add(ParagraphStyle(name="ObservationBox", parent=styles["Normal"], fontSize=10, fontName="Helvetica", leading=14, leftIndent=10, rightIndent=10, backColor=colors.HexColor("#f8fafc"), borderPadding=10))

    def _header_footer(c, doc):
        c.saveState()
        # Cabecera
        c.setStrokeColor(colors.HexColor("#cbd5e1"))
        c.setLineWidth(1)
        c.line(40, A4[1] - 40, A4[0] - 40, A4[1] - 40)
        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(colors.HexColor("#475569"))
        c.drawString(40, A4[1] - 32, "INFORME EJECUTIVO DE AUDITORÍA DE INVENTARIO")
        c.drawRightString(A4[0] - 40, A4[1] - 32, "Documento Interno")
        
        # Pie de página
        c.line(40, 40, A4[0] - 40, 40)
        c.setFont("Helvetica", 8)
        c.drawString(40, 28, f"Generado por: Sistema Integrado de Control ERI/ERU")
        
        c.drawCentredString(A4[0] / 2.0, 28, f"Fecha de emisión: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        
        c.drawRightString(A4[0] - 40, 28, f"Página {doc.page}")
        c.restoreState()
        
    doc = BaseDocTemplate(buffer, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=60, bottomMargin=60)
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates(PageTemplate(id="main", frames=[frame], onPage=_header_footer))

    elements = []
    
    # Encabezado del Documento
    elements.append(Paragraph("Resumen de Auditoría: Exactitud de Inventario y Ubicación", styles["DocTitle"]))
    elements.append(Paragraph(f"<b>Centro de Operaciones / Almacén:</b> {almacen_actual}", styles["NormalText"]))
    elements.append(Spacer(1, 20))

    # Tabla de KPIs con estilo empresarial
    data = [
        ["Indicador Analizado", "Módulo ERI", "Módulo ERU"],
        ["Exactitud General (%)", f"{met_eri.get('exactitud', 0):.2f}%", f"{met_eru.get('exactitud', 0):.2f}%"],
        ["Registros Conformes", str(met_eri.get('ok', 0)), str(met_eru.get('ok', 0))],
        ["Discrepancias Halladas", str(met_eri.get('error', 0)), str(met_eru.get('error', 0))]
    ]

    tbl = Table(data, colWidths=[2.5 * inch, 1.8 * inch, 1.8 * inch], hAlign="CENTER")
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")), # Fondo oscuro para cabecera
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "LEFT"), # Primera columna a la izquierda
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8fafc"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
    ]))
    
    elements.append(Paragraph("1. Cuadro de Mando Integral (KPIs)", styles["SubSection"]))
    elements.append(tbl)
    elements.append(Spacer(1, 25))

    # Sección ERI
    elements.append(Paragraph("2. Detalle de Registro de Inventario (ERI)", styles["SubSection"]))
    if met_eri:
        img_eri = generar_grafico_pastel_estilizado("Distribución Teórico vs Físico", met_eri.get("ok", 0), met_eri.get("error", 0))
        elements.append(Image(img_eri, width=5.8 * inch, height=3.8 * inch, hAlign="CENTER"))
    
    if sugerencia_eri:
        elements.append(Paragraph("<b>Observaciones del Auditor:</b>", styles["NormalText"]))
        elements.append(Spacer(1, 5))
        texto_formateado = sugerencia_eri.replace("\n", "<br/>")
        elements.append(Paragraph(texto_formateado, styles["ObservationBox"]))
    
    elements.append(PageBreak())

    # Sección ERU
    elements.append(Paragraph("3. Detalle de Registro de Ubicaciones (ERU)", styles["SubSection"]))
    if met_eru:
        img_eru = generar_grafico_pastel_estilizado("Precisión de Ubicaciones Físicas", met_eru.get("ok", 0), met_eru.get("error", 0))
        elements.append(Image(img_eru, width=5.8 * inch, height=3.8 * inch, hAlign="CENTER"))
    
    if sugerencia_eru:
        elements.append(Paragraph("<b>Observaciones del Auditor:</b>", styles["NormalText"]))
        elements.append(Spacer(1, 5))
        texto_formateado = sugerencia_eru.replace("\n", "<br/>")
        elements.append(Paragraph(texto_formateado, styles["ObservationBox"]))

    # 🌟 NUEVO: Sección de Códigos Inválidos
    if escaneos_invalidos:
        elements.append(PageBreak()) # Saltamos a una nueva página para esta tabla
        elements.append(Paragraph("4. Registro de Códigos Externos / Inválidos", styles["SubSection"]))
        elements.append(Paragraph("La siguiente tabla detalla los productos físicos encontrados durante la auditoría que no corresponden al inventario teórico de esta sede.", styles["NormalText"]))
        elements.append(Spacer(1, 15))

        # Crear cabecera de la tabla
        data_invalidos = [["Código Escaneado Físicamente", "Sede / Almacén Detectado en Sistema"]]
        
        # Llenar la tabla con los datos guardados en memoria
        for item in escaneos_invalidos:
            data_invalidos.append([item["codigo"], item["sede"]])
            
        # Estilos corporativos de la tabla de inválidos (Estilo de alerta)
        tbl_invalidos = Table(data_invalidos, colWidths=[3.5 * inch, 2.5 * inch], hAlign="CENTER")
        tbl_invalidos.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ef4444")), # Fondo rojo
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ("TOPPADDING", (0, 0), (-1, 0), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#fef2f2"), colors.white]), 
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#fca5a5")),
        ]))
        
        elements.append(tbl_invalidos)


    # Cierre
    elements.append(Spacer(1, 40))
    elements.append(Paragraph("<i>Fin del documento. Este informe es confidencial y para uso interno exclusivo de la gerencia de operaciones.</i>", styles["Metadata"]))

    doc.build(elements)
    buffer.seek(0)
    return buffer