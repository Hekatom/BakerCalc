import os

OUTPUT_FILE = "views_dump.txt"

def dump_views_files(root_path):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        for current_path, dirs, files in os.walk(root_path):

            # Buscar archivos llamados exactamente "views.py"
            if "views.py" in files:
                full_path = os.path.join(current_path, "views.py")

                # Escribir encabezado
                out.write(f"{full_path}\n")
                out.write("-" * 80 + "\n")

                # Leer y escribir contenido completo
                try:
                    with open(full_path, "r", encoding="utf-8") as f:
                        out.write(f.read())
                except Exception as e:
                    out.write(f"[ERROR AL LEER ARCHIVO: {e}]\n")

                out.write("\n" + "-" * 80 + "\n\n")

    print(f"Dump generado en: {OUTPUT_FILE}")


if __name__ == "__main__":
    current_directory = os.getcwd()
    dump_views_files(current_directory)
