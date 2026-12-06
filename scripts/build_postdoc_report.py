"""Genera figuras originales y un reporte DOCX/Markdown a partir de una ejecución real del demo."""

import argparse
import csv
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Circle, Polygon, PolyLine
from reportlab.lib.colors import HexColor, Color, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", "C:/Windows/Fonts/arialbd.ttf"))

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "reporte_posdoc_20261206"
OUT = ROOT / "reports" / "posdoc"
FIG = OUT / "figures"
EVIDENCE = OUT / "evidence"
REPO = "https://github.com/zAcriux/nanoh2-her"
BLUE, TEAL, ORANGE, INK, GRAY = [HexColor(v) for v in ["#255a85", "#16847c", "#ce7a2e", "#183044", "#687787"]]
PALE = HexColor("#eef3f6")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_rows(path):
    with Path(path).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def label(d, x, y, text, size=11, color=INK, anchor="start", bold=False):
    d.add(String(x, y, str(text), fontName="Arial-Bold" if bold else "Arial", fontSize=size,
                 fillColor=color, textAnchor=anchor))


def box(d, x, y, w, h, lines, color=BLUE, fill=PALE, size=11):
    d.add(Rect(x, y, w, h, rx=7, ry=7, strokeColor=color, fillColor=fill, strokeWidth=1.2))
    for i, line in enumerate(lines):
        label(d, x+w/2, y+h/2+(len(lines)-1)*size*.62-i*size*1.3, line, size, color, "middle", i == 0)


def arrow(d, x1, y1, x2, y2, color=GRAY):
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.6))
    angle = math.atan2(y2-y1, x2-x1)
    back = [(x2-8*math.cos(angle+a), y2-8*math.sin(angle+a)) for a in [-.45, .45]]
    d.add(Polygon([x2, y2, *back[0], *back[1]], fillColor=color, strokeColor=color))


def save_figure(name, d):
    FIG.mkdir(parents=True, exist_ok=True)
    pdf = FIG / (name + ".pdf")
    renderPDF.drawToFile(d, str(pdf))
    renderSVG.drawToFile(d, str(FIG / (name + ".svg")))
    dependencies = Path(sys.executable).parent.parent
    poppler = dependencies / "native" / "poppler" / "Library" / "bin" / "pdftoppm.exe"
    subprocess.run([str(poppler), "-singlefile", "-r", "210", "-png", str(pdf), str(FIG / name)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def data_evidence():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    for cycle in ["cycle_001", "cycle_002"]:
        target = EVIDENCE / cycle
        target.mkdir(exist_ok=True)
        for name in ["metrics.json", "learning_curves.json", "test_predictions.csv", "splits.json"]:
            shutil.copyfile(RUN / cycle / name, target / name)
        metadata = read_json(RUN / cycle / "metadata.json")
        metadata["parent"] = "cycle_001" if cycle == "cycle_002" else None
        (target / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copyfile(RUN / "suggestions" / "summary.json", EVIDENCE / "selection_summary.json")


def figures():
    data_evidence()
    d = Drawing(650, 240)
    label(d, 325, 220, "Representación nominal del sistema de materiales", 15, INK, "middle", True)
    centers = [(100, 125, "NiO", BLUE), (275, 125, "RuO2", TEAL), (450, 125, "Bi2O3", ORANGE)]
    for x, y, text, color in centers:
        d.add(Circle(x, y, 42, strokeColor=color, fillColor=Color(color.red, color.green, color.blue, alpha=.15), strokeWidth=2))
        label(d, x, y-5, text, 18, color, "middle", True)
        label(d, x, 62, "fracción de matriz", 11, GRAY, "middle")
    for x in [157, 332]:
        label(d, x, 120, "+", 22, GRAY, "middle")
    box(d, 537, 87, 92, 80, ["Ru y Pt", "añadidos", "% masa"], color=BLUE)
    label(d, 325, 25, "Esquema de variables, no micrografía ni estructura cristalina observada.", 10, GRAY, "middle")
    save_figure("01_materiales", d)

    d = Drawing(650, 320)
    label(d, 325, 301, "Ciclo de aprendizaje activo con medición experimental", 15, INK, "middle", True)
    steps = [(20, 180, ["1. Registrar", "composición y", "resultados medidos"]),
             (242, 180, ["2. Entrenar", "cinco redes", "por grupos"]),
             (464, 180, ["3. Cribar", "incertidumbre", "y restricciones"]),
             (464, 40, ["4. Seleccionar", "lote diverso", "de candidatos"]),
             (242, 40, ["5. Medir", "HER en laboratorio", "y caracterizar"]),
             (20, 40, ["6. Actualizar", "añadir mediciones", "y reentrenar"])]
    for x, y, lines in steps:
        box(d, x, y, 166, 85, lines, color=ORANGE if lines[0].startswith("5") else BLUE)
    for x1,y1,x2,y2 in [(186,222,242,222),(408,222,464,222),(547,180,547,125),
                           (464,82,408,82),(242,82,186,82),(103,125,103,180)]:
        arrow(d,x1,y1,x2,y2)
    label(d,325,9,"En el demo, las mediciones se simulan. El software no controla equipos.",10,GRAY,"middle")
    save_figure("02_ciclo_activo", d)

    d = Drawing(650, 170)
    label(d,325,151,"Particiones independientes por grupo",15,INK,"middle",True)
    colors = [BLUE,TEAL,ORANGE,GRAY]
    for y, counts, name in [(88,[132,36,36,36],"Ciclo 1: 240"),(36,[140,36,36,36],"Ciclo 2: 248")]:
        label(d,10,y+10,name,11)
        x=122
        for n,color in zip(counts,colors):
            w=500*n/248
            d.add(Rect(x,y,w,30,fillColor=color,strokeColor=white))
            label(d,x+w/2,y+10,n,12,white,"middle",True)
            x+=w
    for x,name,color in zip([40,200,365,525],["Entrenamiento","Validación","Calibración","Prueba"],colors):
        d.add(Rect(x,4,10,10,fillColor=color,strokeColor=color)); label(d,x+15,4,name,10)
    save_figure("03_particiones", d)

    d = Drawing(650, 290)
    label(d,325,270,"Una red del ensemble: 10 → 32 → 16 → 3",15,INK,"middle",True)
    xs=[95,250,405,560]
    for layer,(x,n,color) in enumerate(zip(xs,[8,8,6,3],[BLUE,TEAL,TEAL,ORANGE])):
        ys=np.linspace(70,220,n)
        for y in ys:
            d.add(Circle(x,float(y),8,fillColor=color,strokeColor=color))
        if layer:
            for y1 in np.linspace(70,220,[8,8,6][layer-1]):
                for y2 in ys:
                    d.add(Line(xs[layer-1]+8,float(y1),x-8,float(y2),strokeColor=HexColor("#d2dee6"),strokeWidth=.35))
        for y in ys:
            d.add(Circle(x,float(y),8,fillColor=color,strokeColor=color))
    for x,title,detail in zip(xs,["10 entradas","32 neuronas","16 neuronas","3 respuestas"],
                              ["8 numéricas + 2 códigos","tanh","tanh","salida lineal"]):
        label(d,x,44,title,12,INK,"middle",True); label(d,x,26,detail,10,GRAY,"middle")
    label(d,325,7,"5 redes independientes; 931 parámetros por red. Se omiten nodos para facilitar la lectura.",10,GRAY,"middle")
    save_figure("04_arquitectura",d)

    first=read_json(RUN/"cycle_001"/"metrics.json"); second=read_json(RUN/"cycle_002"/"metrics.json")
    d=Drawing(650,280)
    label(d,325,261,"Error de predicción en la demostración sintética",15,INK,"middle",True)
    keys=["overpotential_mv","faradaic_efficiency_pct","current_retention_pct"]
    titles=["Sobrepotencial (mV)","Eficiencia (p.p.)","Retención (p.p.)"]
    for panel,(key,title) in enumerate(zip(keys,titles)):
        left=35+panel*214; bottom=58; width=175; height=153
        values=[first["neural_ensemble_test"][key]["mae"],second["neural_ensemble_test"][key]["mae"],
                first["ridge_test"][key]["mae"],second["ridge_test"][key]["mae"]]
        top=max(values)*1.27
        label(d,left+width/2,229,title,11,INK,"middle",True)
        d.add(Line(left,bottom,left,bottom+height,strokeColor=GRAY)); d.add(Line(left,bottom,left+width,bottom,strokeColor=GRAY))
        for i in range(5):
            val=top*i/4; y=bottom+height*i/4
            d.add(Line(left,y,left+width,y,strokeColor=HexColor("#e3e8ed"),strokeWidth=.5))
            label(d,left-5,y-3,f"{val:.2f}" if top<2 else f"{val:.1f}",8,GRAY,"end")
        for i,(val,color) in enumerate(zip(values,[BLUE,TEAL,ORANGE,GRAY])):
            x=left+11+i*40; h=height*val/top
            d.add(Rect(x,bottom,23,h,fillColor=color,strokeColor=color))
            label(d,x+11.5,bottom+h+5,f"{val:.3f}",8,INK,"middle")
            label(d,x+11.5,bottom-13,["Red 1","Red 2","Ridge 1","Ridge 2"][i],8,GRAY,"middle")
    label(d,325,16,"Menor MAE es mejor. Cada panel tiene su propia escala; p.p. = puntos porcentuales.",10,GRAY,"middle")
    save_figure("05_errores",d)

    data=read_rows(RUN/"cycle_002"/"test_predictions.csv")
    obs=np.array([float(r["observed_overpotential_mv"]) for r in data]); pred=np.array([float(r["predicted_overpotential_mv"]) for r in data])
    lo=np.array([float(r["lower_overpotential_mv"]) for r in data]); hi=np.array([float(r["upper_overpotential_mv"]) for r in data])
    d=Drawing(650,310); label(d,325,291,"Predicción de sobrepotencial e intervalos: ciclo 2",15,INK,"middle",True)
    x0,y0,w,h=70,48,510,210; low=min(obs.min(),lo.min())-5; high=max(obs.max(),hi.max())+5
    px=lambda val: x0+w*(val-low)/(high-low); py=lambda val:y0+h*(val-low)/(high-low)
    for val in np.linspace(low,high,6):
        x=px(val); y=py(val)
        d.add(Line(x,y0,x,y0+h,strokeColor=PALE)); d.add(Line(x0,y,x0+w,y,strokeColor=PALE))
        label(d,x,y0-15,f"{val:.0f}",9,GRAY,"middle"); label(d,x0-8,y-3,f"{val:.0f}",9,GRAY,"end")
    d.add(Line(x0,y0,x0+w,y0+h,strokeColor=GRAY,strokeWidth=1,strokeDashArray=[4,4]))
    for a,b,c,e in zip(obs,pred,lo,hi):
        x=px(a); d.add(Line(x,py(c),x,py(e),strokeColor=HexColor("#a9c7db"),strokeWidth=1.2)); d.add(Circle(x,py(b),2.8,fillColor=BLUE,strokeColor=BLUE))
    label(d,325,9,"Valor observado sintético (mV); eje vertical: predicción e intervalo (mV). n = 36.",10,GRAY,"middle")
    save_figure("06_predicciones",d)

    curves=read_json(RUN/"cycle_001"/"learning_curves.json")
    d=Drawing(650,255); label(d,325,235,"Curvas de validación de las cinco redes: ciclo 1",15,INK,"middle",True)
    plot=LinePlot(); plot.x=60; plot.y=47; plot.width=545; plot.height=160
    plot.data=[[(i+1,math.log10(max(val,1e-8))) for i,val in enumerate(m["validation_loss"])] for m in curves]
    plot.xValueAxis.valueMin=0; plot.xValueAxis.labels.fontSize=9; plot.yValueAxis.labels.fontSize=9
    for i,color in enumerate([BLUE,TEAL,ORANGE,GRAY,HexColor("#8062a3")]):
        plot.lines[i].strokeColor=color; plot.lines[i].strokeWidth=1.4
    d.add(plot)
    label(d,325,10,"Época (eje horizontal); log10 del MSE estandarizado de validación (eje vertical).",10,GRAY,"middle")
    save_figure("07_aprendizaje",d)


def hyperlink(paragraph, text, url):
    rel=paragraph.part.relate_to(url,"http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",is_external=True)
    link=OxmlElement("w:hyperlink"); link.set(qn("r:id"),rel)
    run=OxmlElement("w:r"); props=OxmlElement("w:rPr"); color=OxmlElement("w:color"); color.set(qn("w:val"),"255A85"); props.append(color); run.append(props)
    content=OxmlElement("w:t"); content.text=text; run.append(content); link.append(run); paragraph._p.append(link)


def make_document():
    if not (FIG/"08_aplicacion.png").exists():
        raise RuntimeError("Falta la captura real 08_aplicacion.png. Capturar la ventana antes de generar el documento final.")
    m1=read_json(RUN/"cycle_001"/"metrics.json"); m2=read_json(RUN/"cycle_002"/"metrics.json")
    meta=read_json(RUN/"cycle_001"/"metadata.json")
    doc=Document(); sec=doc.sections[0]
    sec.page_width=Inches(8.5); sec.page_height=Inches(11)
    sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
    sec.header_distance=sec.footer_distance=Inches(.45)
    for name in ["Normal","Title","Subtitle","Heading 1","Heading 2","Caption","Header","Footer"]:
        style=doc.styles[name]; style.font.name="Times New Roman"; style.font.color.rgb=RGBColor(0,0,0)
        fonts=style.element.get_or_add_rPr().rFonts
        for attribute in ["asciiTheme","hAnsiTheme","eastAsiaTheme","cstheme"]:
            fonts.attrib.pop(qn("w:"+attribute),None)
        for attribute in ["ascii","hAnsi","eastAsia","cs"]:
            fonts.set(qn("w:"+attribute),"Times New Roman")
    normal=doc.styles["Normal"]; normal.font.size=Pt(12); normal.paragraph_format.line_spacing=1.1; normal.paragraph_format.space_after=Pt(6)
    doc.styles["Title"].font.size=Pt(18); doc.styles["Heading 1"].font.size=Pt(15); doc.styles["Heading 2"].font.size=Pt(13)
    for name in ["Heading 1","Heading 2"]:
        doc.styles[name].paragraph_format.space_before=Pt(10); doc.styles[name].paragraph_format.space_after=Pt(6)
    doc.styles["Caption"].font.size=Pt(10); doc.styles["Caption"].font.italic=False
    doc.styles["Caption"].font.bold=False
    for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"): border.set(qn("w:val"),"nil")
    header=sec.header.paragraphs[0]; header.text="NanoH2, reporte técnico posdoctoral"; header.style="Header"; header.runs[0].font.size=Pt(9)
    footer=sec.footer.paragraphs[0]; footer.text="Prototipo con datos sintéticos"; footer.runs[0].font.size=Pt(9)
    tab=OxmlElement("w:ptab")
    for k,v in [("alignment","right"),("relativeTo","margin"),("leader","none")]: tab.set(qn("w:"+k),v)
    footer.add_run()._r.append(tab); field=OxmlElement("w:fldSimple"); field.set(qn("w:instr"),"PAGE"); footer._p.append(field)
    doc.core_properties.title="NanoH2: modelo y funcionamiento"; doc.core_properties.subject="Reporte técnico para seguimiento posdoctoral"
    doc.core_properties.author="Proyecto NanoH2"; doc.core_properties.keywords="HER; aprendizaje activo; nanomateriales; Ru; Pt; demostración sintética"
    md=["# NanoH2: modelo y funcionamiento\n\nReporte técnico para seguimiento posdoctoral. 6 de diciembre de 2026.\n"]
    def p(text, note=None):
        para=doc.add_paragraph(text)
        if note: para.add_run("[["+note+"]]")
        md.append(text+(" ["+note+"]" if note else "")+"\n")
        return para
    def h(text): doc.add_heading(text,1); md.append("\n## "+text+"\n")
    def page(title): doc.add_page_break(); h(title)
    def fig(name, caption, width=6.2):
        para=doc.add_paragraph(); para.paragraph_format.keep_with_next=True; para.alignment=WD_ALIGN_PARAGRAPH.CENTER
        para.add_run().add_picture(str(FIG/(name+".png")),width=Inches(width))
        para.paragraph_format.space_after=Pt(3)
        cp=doc.add_paragraph(caption,"Caption"); cp.paragraph_format.space_after=Pt(8)
        md.append(f"![{caption}](figures/{name}.png)\n\n{caption}\n")
    def table(headers,rows,widths):
        t=doc.add_table(rows=1,cols=len(headers)); t.autofit=False
        def is_number(value):
            try: float(str(value)); return True
            except ValueError: return False
        numeric_columns={i for i in range(len(headers)) if rows and all(is_number(row[i]) for row in rows)}
        for i,w in enumerate(widths): t.columns[i].width=Inches(w)
        for i,title in enumerate(headers): t.rows[0].cells[i].text=title
        for row in rows:
            cells=t.add_row().cells
            for i,val in enumerate(row): cells[i].text=str(val)
        for ri,row in enumerate(t.rows):
            for ci,cell in enumerate(row.cells):
                cell.width=Inches(widths[ci]); props=cell._tc.get_or_add_tcPr()
                borders=OxmlElement("w:tcBorders")
                for edge in ["top","left","bottom","right"]:
                    b=OxmlElement("w:"+edge); b.set(qn("w:val"),"single"); b.set(qn("w:sz"),"4"); b.set(qn("w:color"),"D9D9D9"); borders.append(b)
                props.append(borders)
                if ri==0:
                    shade=OxmlElement("w:shd"); shade.set(qn("w:fill"),"E9EDF0"); props.append(shade)
                for para in cell.paragraphs:
                    para.paragraph_format.space_after=Pt(4); para.paragraph_format.space_before=Pt(4); para.paragraph_format.line_spacing=1.02
                    if ci in numeric_columns: para.alignment=WD_ALIGN_PARAGRAPH.RIGHT
                    if ri==0: para.paragraph_format.keep_with_next=True
                    for run in para.runs: run.font.name="Times New Roman"; run.font.size=Pt(10.5); run.bold=ri==0
            trpr=row._tr.get_or_add_trPr(); cant=OxmlElement("w:cantSplit"); trpr.append(cant)
            if ri==0: repeat=OxmlElement("w:tblHeader"); trpr.append(repeat)
        md.append("| "+" | ".join(headers)+" |\n| "+" | ".join(["---"]*len(headers))+" |\n"+"\n".join("| "+" | ".join(map(str,row))+" |" for row in rows)+"\n")

    doc.add_paragraph("NanoH2: modelo y funcionamiento","Title")
    p("Reporte técnico para seguimiento posdoctoral\n6 de diciembre de 2026")
    h("Resumen ejecutivo")
    p("Se desarrolló un prototipo ejecutable para organizar la exploración de matrices híbridas de NiO, RuO₂ y Bi₂O₃ funcionalizadas con Ru y Pt para la reacción de evolución de hidrógeno (HER). El sistema aprende relaciones entre composición nominal, preparación y desempeño electroquímico, propone candidatos y se actualiza al incorporar mediciones.")
    p("La entrega actual demuestra el funcionamiento del software con datos sintéticos. No se han incorporado mediciones de estos materiales ni se ha validado su capacidad predictiva experimental. El avance documentado es una plataforma de trabajo y un flujo reproducible, no el descubrimiento de una formulación óptima.")
    fig("01_materiales","Figura 1. Variables nominales de la familia de materiales. Ilustración original del proyecto; no representa fases, interfases o morfologías observadas.")
    p("La aplicación cuenta con interfaz Windows, lanzador que detecta Python y herramientas para entrenar, seleccionar y actualizar. El ciclo de demostración usa cinco redes, evalúa 600 candidatos, selecciona ocho y reentrena con 248 registros. El siguiente paso científico es reunir y validar datos experimentales comparables.")

    page("1. Objetivo y contexto electroquímico")
    p("El objetivo principal es reducir la magnitud del sobrepotencial a una densidad de corriente definida, manteniendo eficiencia farádica y retención de corriente aceptables. Comparar catalizadores requiere un protocolo común; el sobrepotencial a 10 mA/cm² de área geométrica es un descriptor de evaluación utilizado en trabajos de benchmarking de HER.","FN1")
    table(["Parámetro","Configuración inicial"],[
        ["Reacción y electrolito","HER, KOH 1 M"],["Temperatura de evaluación","25 °C"],["Corriente de evaluación","|j| = 10 mA/cm², área geométrica"],
        ["Referencia de potencial","Electrodo reversible de hidrógeno (RHE)"],["Compensación iR","95 %, valor inicial configurable"],
        ["Evaluación de estabilidad","24 h, cronoamperometría a -0.10 V frente a RHE"],
        ["Respuestas","Sobrepotencial (mV), eficiencia farádica (%), retención (%)"]],[2.35,4.15])
    p("KOH 1 M, 25 °C, evaluación a 10 mA/cm² y duración de 24 h fueron las condiciones elegidas para iniciar el proyecto. La compensación iR y el potencial fijo de estabilidad son propuestas de configuración: deben ajustarse al protocolo realmente aplicado antes de capturar resultados.")
    p("Existen antecedentes de HER alcalina en Pt sobre NiO/Ni y en Pt-Ru/RuO₂; se usan para contextualizar la familia elegida, no como validación del híbrido ternario ni como datos de entrenamiento.","FN2")

    page("2. Datos de entrada y definiciones")
    table(["Entrada","Convención y rango inicial"],[
        ["NiO, RuO₂ y Bi₂O₃","Tres fracciones másicas nominales de la matriz; suman 1"],
        ["Ru de funcionalización","0 a 5 % masa del catalizador activo final"],["Pt de funcionalización","0 a 3 % masa del catalizador activo final"],
        ["Tratamiento térmico","200 a 500 °C; 1 a 4 h"],["Carga de catalizador","0.1 a 1.0 mg/cm² de área geométrica"],
        ["Soporte y método","Glassy carbon e impregnación en el diseño inicial"]],[2.35,4.15])
    p("Son ocho entradas numéricas y dos codificaciones categóricas en la configuración actual. Las fracciones se refieren a la matriz antes de funcionalizar; las cargas de Ru y Pt se expresan respecto de la masa final de catalizador activo, excluyendo sustrato y aglutinante. No se deben mezclar fracciones másicas, atómicas o de precursores.")
    p("El contenido de metales preciosos cuenta también el Ru que ya forma parte de RuO₂. Si a es el porcentaje total de Ru y Pt añadidos y x es la fracción de RuO₂ en la matriz, el porcentaje nominal total se calcula como a + (100 - a) × x × 101.07 / 133.068.")
    p("La eficiencia farádica se define como 100 × 2F n(H₂) / Q para la misma ventana de cuantificación. La retención es 100 × |j final| / |j inicial| al potencial fijo configurado y puede superar 100 % por activación. No equivale por sí misma a conservación de la fase o de la morfología.")
    p("Cada fila conserva un identificador único, grupo experimental, procedencia y tipo de dato. Las réplicas dependientes comparten grupo. Las tres respuestas deben estar medidas para entrenar: no se rellenan resultados ausentes con cero ni con predicciones. Los datos sintéticos y experimentales no se mezclan.")

    page("3. Flujo de aprendizaje y separación de datos")
    fig("02_ciclo_activo","Figura 2. Flujo implementado. La medición real y la caracterización requieren trabajo experimental; la demostración reemplaza esa etapa por una función ficticia.")
    p("Los grupos completos se reservan para entrenamiento, validación, calibración y prueba. La validación determina la parada temprana; la calibración fija la anchura de intervalos y la prueba se usa para evaluar. La estandarización solo utiliza datos de entrenamiento.")
    fig("03_particiones","Figura 3. Particiones del demo. Al actualizar se agregan ocho grupos al entrenamiento y se conservan los otros conjuntos.")
    p("El mínimo de 30 grupos es un requisito operativo de este prototipo, no una garantía de precisión. La asignación correcta de grupos depende de la independencia de las mediciones y puede requerir agrupar por espécimen, lote, fuente o laboratorio.")

    page("4. Red neuronal y entrenamiento")
    fig("04_arquitectura","Figura 4. Arquitectura multisalida de una red. Los cinco miembros tienen inicializaciones y remuestreos por grupo diferentes; la media del ensemble es la predicción.")
    p("El ensemble busca estimar el desacuerdo entre redes, inspirado en el uso de múltiples modelos para cuantificar incertidumbre. Esta implementación utiliza MSE y bootstrap por grupos; no reproduce el modelo probabilístico completo del artículo de referencia.","FN3")
    table(["Componente","Implementación"],[
        ["Arquitectura actual","10 → 32 → 16 → 3; 931 parámetros por red"],["Activaciones","tanh en capas ocultas; salida lineal"],
        ["Ensemble","5 redes; 4 655 parámetros en total"],["Pérdida y optimizador","MSE de respuestas estandarizadas; Adam con decaimiento desacoplado"],
        ["Tasa, lote y regularización","0.003; lote de 32; decaimiento de pesos de 0.0001"],
        ["Parada y reproducibilidad","Máximo 600 épocas, paciencia 60; semilla 42"]],[2.35,4.15])
    p("La salida lineal no asegura valores físicamente válidos. La selección excluye medias no físicas. El modelo es tabular y nominal: no estima una red cristalina, una energía DFT ni un mecanismo de reacción.")

    page("5. Incertidumbre y selección de candidatos")
    p("La desviación estándar entre redes mide desacuerdo, no error total. Se calibra utilizando grupos separados: para cada grupo se toma el máximo de |observación - media| / máximo(desviación, piso), sobre sus filas y las tres respuestas. El cuantil usa el rango ceil[(n + 1) × cobertura].")
    p("Los intervalos son media ± cuantil × máximo(desviación, piso). La interpretación conformal requiere intercambiabilidad; su cobertura es marginal y no garantiza el acierto de cada composición elegida. La selección adaptativa y la reutilización de calibración en ciclos posteriores pueden romper esa garantía.","FN4")
    table(["Filtro o criterio","Regla aplicada"],[
        ["Dominio de entrada","Categorías conocidas, rangos observados y distancia a entrenamiento"],
        ["Eficiencia y retención","Límite inferior calibrado ≥ 95 % y ≥ 90 %, respectivamente"],
        ["Metales preciosos","Contenido nominal total ≤ 80 % por defecto; cuenta Ru en RuO₂"],
        ["Costo","Solo se limita si se aportan costos propios y se configura un máximo"],
        ["Adquisición","Minimizar LCB = media de eta - beta × desviación de eta; beta inicial = 1"],
        ["Diversidad del lote","Penalizar candidatos cercanos a los ya seleccionados"]],[2.25,4.25])
    p("Se excluyen candidatos ya medidos y duplicados. Si nadie satisface las restricciones, se entrega un lote vacío con razones; no se relajan los umbrales automáticamente. La distancia al dominio es una heurística, no prueba que una combinación sea sintetizable o estable.")
    p("La implementación realiza una optimización restringida de sobrepotencial. No construye una frontera de Pareto ni garantiza convergencia al óptimo global.")

    page("6. Resultados de la demostración sintética")
    p("Se generaron 240 registros ficticios en grupos distintos, sin extraer etiquetas de artículos. La función generadora incorpora tendencias arbitrarias para probar regresión no lineal. No permite concluir si Bi₂O₃, NiO, RuO₂, Ru o Pt mejoran o perjudican la actividad real.")
    fig("05_errores","Figura 5. MAE de la red y de regresión ridge sobre los mismos 36 grupos de prueba. Las unidades y escalas son distintas por respuesta.")
    table(["Respuesta","MAE, ciclo 1","MAE, ciclo 2","R², ciclo 2"],[[title,f"{m1['neural_ensemble_test'][key]['mae']:.3f}",f"{m2['neural_ensemble_test'][key]['mae']:.3f}",f"{m2['neural_ensemble_test'][key]['r2']:.3f}"] for key,title in [("overpotential_mv","Sobrepotencial, mV"),("faradaic_efficiency_pct","Eficiencia, p.p."),("current_retention_pct","Retención, p.p.")]], [2.35,1.4,1.4,1.35])
    p("De 600 candidatos, 514 pasaron los filtros y 86 se excluyeron. Se seleccionaron ocho; sus respuestas se simularon y el sistema se reentrenó con 248 registros. En este ejemplo disminuye el MAE de sobrepotencial y retención, pero aumenta el de eficiencia farádica. Ridge predice la eficiencia mejor que la red en ambos ciclos.")

    page("7. Diagnóstico de aprendizaje e intervalos")
    fig("06_predicciones","Figura 6. Valores sintéticos de prueba y predicciones del ciclo 2, con intervalos calibrados. La línea discontinua indica coincidencia ideal; las barras no son errores instrumentales.",5.7)
    fig("07_aprendizaje","Figura 7. Pérdida de validación de los cinco miembros. Cada red conserva los pesos de su mejor época de validación.",5.7)
    p("La cobertura conjunta observada fue 77.8 % en el ciclo 1 y 100 % en el ciclo 2, frente a un objetivo nominal de 90 %. La anchura media del intervalo de sobrepotencial fue 57.97 y 75.28 mV. Con 36 grupos existe variabilidad de muestreo; la subcobertura inicial y la reutilización adaptativa de calibración impiden presentar estos intervalos como garantía experimental.")

    page("8. Aplicación Windows y uso cotidiano")
    fig("08_aplicacion","Figura 8. Captura real de la aplicación local después de ejecutar dos ciclos. Todos los resultados que muestra corresponden a la demostración sintética.",6.2)
    p("NanoH2.exe es un lanzador que encuentra Python 3.10 o posterior, comprueba NumPy y Tkinter y abre la interfaz sin consola. No incorpora un intérprete independiente ni instala bibliotecas. Se debe conservar junto con los archivos del proyecto. El código del lanzador y el script de compilación están incluidos.")
    p("La interfaz actual ejecuta la demostración, repite el ciclo y abre los resultados o la plantilla. El entrenamiento con mediciones reales se realiza con las órdenes train, suggest y update. Por tanto, la interfaz todavía no constituye un gestor completo de campañas experimentales.")
    table(["Orden","Función"],[["init / design","Crear plantilla y candidatos sin respuestas inventadas"],["train","Entrenar con respuestas medidas"],["suggest","Seleccionar candidatos y generar plantilla de medición"],["update","Agregar mediciones y reentrenar preservando conjuntos reservados"]],[1.4,5.1])

    page("9. Validación pendiente y plan experimental")
    p("El uso posdoctoral debe comenzar como apoyo a la planeación y al registro. Para sostener una conclusión científica se necesitan datos reales, evaluación prospectiva y caracterización de la fase que existe durante o después de HER. La composición nominal no demuestra la formación de una interfase ni su permanencia bajo polarización.")
    table(["Etapa","Evidencia necesaria y criterio de avance"],[
        ["Estandarizar mediciones","Fijar protocolo, calibrar referencia y cuantificación de H₂, registrar iR y definir el estado inicial de estabilidad."],
        ["Reunir una campaña inicial","Incluir matrices puras, binarias y ternarias según viabilidad; controles de sustrato y Pt/C externos al modelo; réplicas independientes."],
        ["Caracterizar y registrar","Conservar XRD, XPS, microscopía, BET/ECSA y análisis de composición cuando proceda, antes y después de HER. Estas variables no son entradas del modelo actual."],
        ["Validar predicciones","Comparar con ridge y la media; reservar experimentos nuevos no usados para seleccionar candidatos; examinar MAE, sesgo y cobertura por región."],
        ["Iterar con trazabilidad","Añadir solo mediciones verificadas, conservar modelos previos y registrar propuestas fallidas, costos y restricciones reales de síntesis."]],[1.65,4.85])
    p("No existe un número universal de experimentos que haga confiable esta red. Con datos escasos debe preferirse el método que generalice mejor, incluso si es el modelo lineal. Los umbrales de selección deben acordarse con los objetivos de la campaña y los recursos del laboratorio.")
    p("Los rendimientos de fotocatálisis de Pt/Bi₂O₃/RuO₂ corresponden a un proceso distinto y no son etiquetas intercambiables con sobrepotenciales electroquímicos. La bibliografía se utiliza como contexto y metodología, no como una base de datos ya incorporada.","FN5")

    page("10. Reproducibilidad y entregables")
    p("La ejecución de referencia se generó el 6 de diciembre de 2026, con semilla fija, y conserva métricas, particiones, curvas y predicciones de prueba. Las ocho pruebas de código pasaron. Cubren gradientes por diferencias finitas, grupos y réplicas, validación de datos, retención superior a 100 %, cálculo de Ru en RuO₂, cuantil conformal, ciclo de actualización y caché gráfica compatible con actualizaciones de Python.")
    table(["Elemento","Registro"],[["Versión del núcleo",meta["software_version"]],["Python y NumPy",meta["python_version"]+" y "+meta["numpy_version"]],["Repositorio privado","zAcriux/nanoh2-her"],["Datos reproducibles","reports/posdoc/evidence; ejecución generada por demo"],["Configuración","config.json"],["Fuente del reporte","scripts/build_postdoc_report.py"],["Captura y figuras","reports/posdoc/figures"]],[2.2,4.3])
    p("Repositorio: "); hyperlink(doc.paragraphs[-1],REPO,REPO); md.append(REPO+"\n")
    p("Para repetir la demostración: python -m nanoh2 demo --out runs/nueva_ejecucion. Para ejecutar las comprobaciones: python -m unittest discover -s tests -v. NumPy es la dependencia del núcleo; el generador del reporte requiere además python-docx, ReportLab y un conversor PDF a PNG.")
    p("El hash SHA-256 del conjunto de datos de referencia del primer ciclo es:")
    hashp=doc.add_paragraph(meta["training_data_sha256"]); hashp.runs[0].font.size=Pt(9)
    p("La entrega conserva el código fuente, el lanzador, plantillas, documentación y evidencias sintéticas. No incluye credenciales, recursos del entorno de Codex ni la ruta local de Python de la computadora.")
    h("Conclusión técnica")
    p("NanoH2 dispone de un flujo funcional y reproducible para entrenamiento, estimación de incertidumbre, selección restringida y actualización. Su valor para la investigación en estos híbridos debe demostrarse mediante una campaña experimental prospectiva. Los resultados actuales verifican software y metodología de trabajo; no establecen actividad catalítica real ni una formulación óptima.")

    notes=[
        ("FN1","Charles C. L. McCrory et al., \"Benchmarking Hydrogen Evolving Reaction and Oxygen Evolving Reaction Electrocatalysts for Solar Water Splitting Devices,\" Journal of the American Chemical Society 137 (2015): 4347-4357, resumen y protocolo de evaluación.","Benchmarking Hydrogen Evolving Reaction and Oxygen Evolving Reaction Electrocatalysts for Solar Water Splitting Devices","https://doi.org/10.1021/ja510442p"),
        ("FN2","Kai Ling Zhou et al., \"Platinum Single-Atom Catalyst Coupled with Transition Metal/Metal Oxide Heterostructure for Accelerating Alkaline Hydrogen Evolution Reaction,\" Nature Communications 12 (2021): 3783, resumen; Yiming Zhu et al., \"Facilitating Alkaline Hydrogen Evolution Reaction on the Hetero-Interfaced Ru/RuO2 through Pt Single Atoms Doping,\" Nature Communications 15 (2024): 1447, resumen. DOI del segundo trabajo: 10.1038/s41467-024-45654-9.","Platinum Single-Atom Catalyst Coupled with Transition Metal/Metal Oxide Heterostructure for Accelerating Alkaline Hydrogen Evolution Reaction","https://doi.org/10.1038/s41467-021-24079-8"),
        ("FN3","Balaji Lakshminarayanan, Alexander Pritzel y Charles Blundell, \"Simple and Scalable Predictive Uncertainty Estimation Using Deep Ensembles,\" Advances in Neural Information Processing Systems 30 (2017), resumen y metodología.","Simple and Scalable Predictive Uncertainty Estimation Using Deep Ensembles","https://proceedings.neurips.cc/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html"),
        ("FN4","Anastasios N. Angelopoulos y Stephen Bates, \"A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification,\" arXiv:2107.07511, versión 6 (2022), introducción y fundamentos de split conformal.","A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification","https://arxiv.org/abs/2107.07511"),
        ("FN5","S. H. Hsieh et al., \"Synthesis of Pt Doped Bi2O3/RuO2 Photocatalysts for Hydrogen Production from Water Splitting Using Visible Light,\" Journal of Nanoscience and Nanotechnology 12, no. 7 (2012): 5930-5936, resumen.","Synthesis of Pt Doped Bi2O3/RuO2 Photocatalysts for Hydrogen Production from Water Splitting Using Visible Light","https://doi.org/10.1166/jnn.2012.6396")
    ]
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/"NanoH2_reporte_posdoctoral.docx"; doc.save(path)
    skill=Path.home()/".codex/plugins/cache/openai-primary-runtime/documents/26.1205.12249/skills/documents"
    for marker,text,linked,url in notes:
        patched=OUT/"_working_note.docx"
        subprocess.run([sys.executable,str(skill/"scripts/insert_note.py"),str(path),"--kind","footnote","--marker","[["+marker+"]]","--text",text,"--link-text",linked,"--link-url",url,"--out",str(patched)],check=True,stdout=subprocess.DEVNULL)
        patched.replace(path)
    md.append("\n## Referencias científicas\n")
    md.extend(f"[{marker}] {text} [Fuente]({url})\n" for marker,text,_,url in notes)
    (OUT/"NanoH2_reporte_posdoctoral.md").write_text("\n".join(md),encoding="utf-8")
    subprocess.run([sys.executable,str(skill/"scripts/footnotes_report.py"),str(path),"--require-footnotes"],check=True)
    print(path)


if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--figures-only",action="store_true"); parser.add_argument("--document-only",action="store_true"); args=parser.parse_args()
    if not args.document_only: figures()
    if not args.figures_only: make_document()
