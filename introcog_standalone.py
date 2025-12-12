#!/usr/bin/env python3
"""
IntroCog - Analizador de Papers de Inteligencia Artificial
Extrae resumen, propuesta central y conceptos clave de artículos PDF
Versión con Interfaz Gráfica
"""

import sys
import os
import json
import re
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, ttk

def check_dependencies():
    """Verifica e instala dependencias necesarias"""
    required = {
        'PyPDF2': 'PyPDF2',
        'google.genai': 'google-genai',
        'pydantic': 'pydantic'
    }
    
    missing = []
    
    for module, package in required.items():
        try:
            __import__(module.split('.')[0])
        except ImportError:
            missing.append(package)
    
    if missing:
        import subprocess
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing, 
                                stdout=subprocess.DEVNULL, 
                                stderr=subprocess.DEVNULL)
            return True
        except subprocess.CalledProcessError:
            return False
    
    return True


def extraer_texto_de_pdf(ruta_pdf):
    """Extrae texto de un archivo PDF y limpia el formato"""
    import PyPDF2
    
    texto = ""
    try:
        with open(ruta_pdf, 'rb') as archivo:
            lector = PyPDF2.PdfReader(archivo)
            
            for pagina in lector.pages:
                texto += pagina.extract_text()
    
    except Exception as e:
        return None, f"Error al leer el PDF: {e}"
    
    # Limpiar formato
    texto = re.sub(r'\s+', ' ', texto).strip()
    
    # Limitar a 25000 caracteres
    if len(texto) > 25000:
        texto = texto[:25000]
    
    return texto, None


def limpiar_esquema_json(schema):
    """Limpia el esquema Pydantic para compatibilidad con Gemini"""
    if 'additionalProperties' in schema:
        del schema['additionalProperties']
    
    if 'properties' in schema:
        for prop in schema['properties'].values():
            limpiar_esquema_json(prop)
    
    return schema


def analizar_paper_con_gemini(texto, api_key):
    """Utiliza la API de Gemini para analizar el paper"""
    from google.genai import Client
    import google.genai as genai
    from pydantic import BaseModel, Field
    
    # Definir estructura de salida
    class AnalisisPaper(BaseModel):
        """Estructura de la salida del análisis del paper."""
        
        model_config = {
            "extra": "forbid"
        }
        
        resumen_abstractivo: str = Field(
            description="Resumen conciso y profesional del artículo, no más de 200 palabras."
        )
        propuesta_central: str = Field(
            description="La tesis o contribución principal del paper, no más de 100 palabras."
        )
        conceptos_clave: list[str] = Field(
            description="Una lista de 10 a 15 términos o frases técnicas esenciales del paper."
        )
    
    # Inicializar cliente
    client = Client(api_key=api_key)
    
    # Obtener y limpiar esquema
    pydantic_schema = AnalisisPaper.model_json_schema()
    esquema_limpio = limpiar_esquema_json(pydantic_schema)
    
    # Construir prompt
    prompt = f"""
    Eres un experto en Inteligencia Artificial. Analiza el siguiente artículo científico
    sobre Robótica Cognitiva/LIA. Tu tarea es extraer de forma precisa y concisa:

    1. Un resumen abstractivo del artículo.
    2. La propuesta o contribución central (la tesis).
    3. Una lista de conceptos clave.

    TEXTO DEL ARTÍCULO:
    ---
    {texto}
    ---
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=esquema_limpio,
                temperature=0.1
            ),
        )
        
        resultado = json.loads(response.text)
        return resultado, None
    
    except Exception as e:
        return None, f"Error en la llamada a Gemini: {e}"


class IntroCogApp:
    """Aplicación GUI para IntroCog"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("IntroCog - Analizador de Papers LIA")
        self.root.geometry("900x700")
        
        # Variables
        self.archivo_pdf = None
        self.resultados = None
        self.api_key = os.environ.get('GEMINI_API_KEY', '')
        
        self.crear_interfaz()
        
    def crear_interfaz(self):
        """Crea la interfaz gráfica"""
        
        # Frame superior - Configuración
        frame_config = ttk.LabelFrame(self.root, text="Configuración", padding=10)
        frame_config.pack(fill='x', padx=10, pady=5)
        
        # API Key
        ttk.Label(frame_config, text="API Key de Gemini:").grid(row=0, column=0, sticky='w', pady=5)
        self.entry_api = ttk.Entry(frame_config, width=50, show='*')
        self.entry_api.grid(row=0, column=1, padx=5, pady=5)
        self.entry_api.insert(0, self.api_key)
        
        ttk.Button(frame_config, text="Mostrar/Ocultar", 
                  command=self.toggle_api_visibility).grid(row=0, column=2, padx=5)
        
        # Ayuda API Key
        ttk.Label(frame_config, text="Obtén tu API Key en: https://aistudio.google.com/apikey", 
                 font=('Arial', 8), foreground='blue').grid(row=1, column=0, columnspan=3, sticky='w')
        
        # Frame archivo
        frame_archivo = ttk.LabelFrame(self.root, text="Archivo PDF", padding=10)
        frame_archivo.pack(fill='x', padx=10, pady=5)
        
        self.label_archivo = ttk.Label(frame_archivo, text="Ningún archivo seleccionado", 
                                      foreground='gray')
        self.label_archivo.pack(side='left', padx=5)
        
        ttk.Button(frame_archivo, text="Seleccionar PDF", 
                  command=self.seleccionar_archivo).pack(side='right', padx=5)
        
        # Frame acciones
        frame_acciones = ttk.Frame(self.root, padding=10)
        frame_acciones.pack(fill='x', padx=10, pady=5)
        
        self.btn_analizar = ttk.Button(frame_acciones, text="Analizar Paper", 
                                       command=self.analizar, state='disabled')
        self.btn_analizar.pack(side='left', padx=5)
        
        self.btn_guardar = ttk.Button(frame_acciones, text="Guardar Resultados", 
                                      command=self.guardar_resultados, state='disabled')
        self.btn_guardar.pack(side='left', padx=5)
        
        self.btn_limpiar = ttk.Button(frame_acciones, text="Limpiar", 
                                      command=self.limpiar)
        self.btn_limpiar.pack(side='left', padx=5)
        
        # Barra de progreso
        self.progress = ttk.Progressbar(self.root, mode='indeterminate')
        self.progress.pack(fill='x', padx=10, pady=5)
        
        # Frame resultados
        frame_resultados = ttk.LabelFrame(self.root, text="Resultados del Análisis", padding=10)
        frame_resultados.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Área de texto con scroll
        self.text_resultados = scrolledtext.ScrolledText(
            frame_resultados, 
            wrap=tk.WORD, 
            font=('Arial', 10),
            state='disabled'
        )
        self.text_resultados.pack(fill='both', expand=True)
        
        # Configurar tags para formato
        self.text_resultados.tag_config('titulo', font=('Arial', 12, 'bold'), foreground='#2196F3')
        self.text_resultados.tag_config('subtitulo', font=('Arial', 11, 'bold'), foreground='#4CAF50')
        self.text_resultados.tag_config('concepto', font=('Arial', 10), foreground='#FF9800')
        
        # Status bar
        self.status = ttk.Label(self.root, text="Listo", relief='sunken', anchor='w')
        self.status.pack(fill='x', side='bottom', padx=10, pady=5)
    
    def toggle_api_visibility(self):
        """Muestra/oculta la API Key"""
        if self.entry_api.cget('show') == '*':
            self.entry_api.config(show='')
        else:
            self.entry_api.config(show='*')
    
    def seleccionar_archivo(self):
        """Abre diálogo para seleccionar archivo PDF"""
        archivo = filedialog.askopenfilename(
            title="Seleccionar archivo PDF",
            filetypes=[("Archivos PDF", "*.pdf"), ("Todos los archivos", "*.*")]
        )
        
        if archivo:
            self.archivo_pdf = archivo
            nombre = Path(archivo).name
            self.label_archivo.config(text=f"{nombre}", foreground='green')
            self.btn_analizar.config(state='normal')
            self.actualizar_status(f"Archivo seleccionado: {nombre}")
    
    def actualizar_status(self, mensaje):
        """Actualiza la barra de estado"""
        self.status.config(text=mensaje)
        self.root.update()
    
    def mostrar_resultados(self, resultados):
        """Muestra los resultados en el área de texto"""
        self.text_resultados.config(state='normal')
        self.text_resultados.delete(1.0, tk.END)
        
        # Título principal
        self.text_resultados.insert(tk.END, "ANÁLISIS DEL PAPER\n\n", 'titulo')
        
        # 1. Resumen
        self.text_resultados.insert(tk.END, "1. RESUMEN ABSTRACTIVO\n", 'subtitulo')
        self.text_resultados.insert(tk.END, "─" * 70 + "\n")
        self.text_resultados.insert(tk.END, resultados['resumen_abstractivo'] + "\n\n")
        
        # 2. Propuesta Central
        self.text_resultados.insert(tk.END, "2. PROPUESTA CENTRAL\n", 'subtitulo')
        self.text_resultados.insert(tk.END, "─" * 70 + "\n")
        self.text_resultados.insert(tk.END, resultados['propuesta_central'] + "\n\n")
        
        # 3. Conceptos Clave
        self.text_resultados.insert(tk.END, "3. CONCEPTOS CLAVE\n", 'subtitulo')
        self.text_resultados.insert(tk.END, "─" * 70 + "\n")
        for i, concepto in enumerate(resultados['conceptos_clave'], 1):
            self.text_resultados.insert(tk.END, f"  {i:2d}. ", 'concepto')
            self.text_resultados.insert(tk.END, f"{concepto}\n")
        
        self.text_resultados.config(state='disabled')
    
    def analizar(self):
        """Ejecuta el análisis del paper"""
        # Validar API Key
        api_key = self.entry_api.get().strip()
        if not api_key:
            messagebox.showerror("Error", "Debes proporcionar una API Key de Gemini")
            return
        
        # Validar archivo
        if not self.archivo_pdf:
            messagebox.showerror("Error", "Debes seleccionar un archivo PDF")
            return
        
        # Deshabilitar botones
        self.btn_analizar.config(state='disabled')
        self.btn_guardar.config(state='disabled')
        self.progress.start()
        
        try:
            # Fase 1: Extraer texto
            self.actualizar_status("Extrayendo texto del PDF...")
            texto, error = extraer_texto_de_pdf(self.archivo_pdf)
            
            if error:
                messagebox.showerror("Error", error)
                return
            
            # Fase 2: Analizar con Gemini
            self.actualizar_status("Analizando con Gemini...")
            resultados, error = analizar_paper_con_gemini(texto, api_key)
            
            if error:
                messagebox.showerror("Error", error)
                return
            
            # Mostrar resultados
            self.resultados = resultados
            self.mostrar_resultados(resultados)
            self.btn_guardar.config(state='normal')
            
            self.actualizar_status("Análisis completado exitosamente")
            messagebox.showinfo("Éxito", "El análisis se completó correctamente")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error inesperado: {e}")
            self.actualizar_status("Error en el análisis")
        
        finally:
            self.progress.stop()
            self.btn_analizar.config(state='normal')
    
    def guardar_resultados(self):
        """Guarda los resultados en un archivo JSON"""
        if not self.resultados:
            return
        
        archivo = filedialog.asksaveasfilename(
            title="Guardar resultados",
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("Todos los archivos", "*.*")],
            initialfile=f"{Path(self.archivo_pdf).stem}_analisis.json"
        )
        
        if archivo:
            try:
                with open(archivo, 'w', encoding='utf-8') as f:
                    json.dump(self.resultados, f, ensure_ascii=False, indent=2)
                
                messagebox.showinfo("Éxito", f"Resultados guardados en:\n{archivo}")
                self.actualizar_status(f"Guardado: {Path(archivo).name}")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar el archivo:\n{e}")
    
    def limpiar(self):
        """Limpia la interfaz"""
        self.archivo_pdf = None
        self.resultados = None
        self.label_archivo.config(text="Ningún archivo seleccionado", foreground='gray')
        self.text_resultados.config(state='normal')
        self.text_resultados.delete(1.0, tk.END)
        self.text_resultados.config(state='disabled')
        self.btn_analizar.config(state='disabled')
        self.btn_guardar.config(state='disabled')
        self.actualizar_status("Listo")


def main():
    """Función principal"""
    # Verificar dependencias
    print("Verificando dependencias...")
    if not check_dependencies():
        print("Error: No se pudieron instalar las dependencias")
        print("Instala manualmente: pip install PyPDF2 google-genai pydantic")
        input("Presiona Enter para salir...")
        sys.exit(1)
    
    # Crear ventana principal
    root = tk.Tk()
    app = IntroCogApp(root)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nProceso cancelado")
        sys.exit(0)
    except Exception as e:
        print(f"Error inesperado: {e}")
        import traceback
        traceback.print_exc()
        input("Presiona Enter para salir...")
        sys.exit(1)
