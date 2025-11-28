import os
import ast

# -----------------------------------------
# Extrae clases y funciones de un archivo .py
# -----------------------------------------
def extract_definitions(py_file_path):
    try:
        with open(py_file_path, "r", encoding="utf-8") as f:
            node = ast.parse(f.read(), filename=py_file_path)
    except Exception:
        return [], []  # Si no se puede parsear

    classes = []
    functions = []

    for item in node.body:
        if isinstance(item, ast.ClassDef):
            classes.append(item.name)
        elif isinstance(item, ast.FunctionDef):
            functions.append(item.name)

    return classes, functions


# -----------------------------------------
# Genera la estructura del directorio
# -----------------------------------------
def save_directory_structure(path, output_file="structure.txt"):
    EXCLUDED_FOLDERS = {"__pycache__", "migrations"}
    EXCLUDED_FILES = {"__init__.py"}

    with open(output_file, "w", encoding="utf-8") as f:
        for root, dirs, files in os.walk(path):

            # Filtrar carpetas excluidas
            dirs[:] = [d for d in dirs if d not in EXCLUDED_FOLDERS]

            # Imprime la carpeta actual
            level = root.replace(path, "").count(os.sep)
            indent = " " * 4 * level
            f.write(f"{indent}{os.path.basename(root)}/\n")

            # Procesar archivos dentro de esta carpeta
            subindent = " " * 4 * (level + 1)

            for file in files:
                if file in EXCLUDED_FILES:
                    continue

                f.write(f"{subindent}{file}\n")

                # Si es archivo .py, obtener clases y funciones
                if file.endswith(".py"):
                    py_path = os.path.join(root, file)
                    classes, functions = extract_definitions(py_path)

                    # Escribir clases
                    for cls in classes:
                        f.write(f"{subindent}    [class] {cls}\n")

                    # Escribir funciones
                    for fn in functions:
                        f.write(f"{subindent}    [func]  {fn}\n")

    print(f"Estructura guardada en: {output_file}")


# -----------------------------------------
# Ejecutar en el directorio actual
# -----------------------------------------
if __name__ == "__main__":
    current_directory = os.getcwd()
    save_directory_structure(current_directory)
