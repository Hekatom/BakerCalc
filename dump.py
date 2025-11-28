import os

OUTPUT_FILE = "dump.txt"

with open(OUTPUT_FILE, "w", encoding="utf-8") as dump:
    for root, dirs, files in os.walk("."):
        for file in files:
            file_path = os.path.join(root, file)

            # Saltar el archivo de salida
            if file_path.endswith(OUTPUT_FILE):
                continue

            dump.write("\n\n==============================\n")
            dump.write(f"FILE: {file_path}\n")
            dump.write("==============================\n\n")

            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    dump.write(f.read())
            except Exception as e:
                dump.write(f"[ERROR leyendo archivo: {e}]\n")
