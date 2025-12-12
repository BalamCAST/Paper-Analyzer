#!/usr/bin/env python3
"""
Script para crear el ejecutable de IntroCog con GUI
"""

import PyInstaller.__main__
import sys
from pathlib import Path

def build_exe():
    """Construye el ejecutable usando PyInstaller"""
    
    print("\n" + "="*70)
    print("CONSTRUYENDO INTROCOG EJECUTABLE (GUI)")
    print("="*70 + "\n")
    
    # Configuración básica de PyInstaller
    args = [
        'introcog.py',  # Script principal
        '--name=IntroCog',  # Nombre del ejecutable
        '--onefile',  # Un solo archivo ejecutable
        '--windowed',  # Sin consola (solo ventana GUI)
        '--icon=NONE',  # Sin icono por ahora
        
        # Opciones de limpieza
        '--clean',  # Limpiar archivos temporales
        '--noconfirm',  # No pedir confirmación
        
        # Directorio de salida
        '--distpath=dist',
        '--workpath=build',
        '--specpath=build',
    ]
    
    print("Iniciando construcción...")
    print(f"Archivo principal: introcog.py")
    print(f"Nombre: IntroCog.exe")
    print(f"Modo: GUI (ventana gráfica)\n")
    
    try:
        # Ejecutar PyInstaller
        PyInstaller.__main__.run(args)
        
        print("\n" + "="*70)
        print("CONSTRUCCIÓN EXITOSA")
        print("="*70)
        print(f"\nEl ejecutable está en: dist/IntroCog.exe")
        print(f"\nPara usar:")
        print(f"   1. Ejecuta IntroCog.exe (doble clic)")
        print(f"   2. Ingresa tu API Key de Gemini en la interfaz")
        print(f"   3. Haz clic en 'Seleccionar PDF'")
        print(f"   4. Haz clic en 'Analizar Paper'")
        print(f"   5. Opcionalmente guarda los resultados en JSON")
        print("\n  Nota: Puedes configurar GEMINI_API_KEY como variable")
        print("   de entorno para no tener que ingresarla cada vez.")
        print("\n" + "="*70 + "\n")
        
    except Exception as e:
        print("\n" + "="*70)
        print("ERROR EN LA CONSTRUCCIÓN")
        print("="*70)
        print(f"\nError: {e}")
        print("\nSolución:")
        print("   1. Verifica que PyInstaller esté instalado: pip install pyinstaller")
        print("   2. Verifica que introcog.py exista en el directorio actual")
        print("\n" + "="*70 + "\n")
        sys.exit(1)

if __name__ == "__main__":
    build_exe()
