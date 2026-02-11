from pathlib import Path
import shutil
import re

# Ruta base
path = Path(input('Ingrese la direccion que contiene los archivos: '))

# Recorremos archivos directamente con Path.iterdir()
for file_path in path.iterdir():
    if file_path.is_file():
        # Extraer nombre antes del punto
        match = re.match(r'^(.*?)(?=\.)', file_path.name)
        if not match:
            continue  # Saltar si no hay coincidencia

        folder_name = match.group(0)
        target_folder = path / folder_name
        target_folder.mkdir(exist_ok=True)

        destino = target_folder / file_path.name

        # Si el archivo ya existe en el destino, eliminarlo para sobrescribir
        if destino.exists():
            destino.unlink()

        shutil.move(str(file_path), str(destino))
        print(f"✅ Movido: {file_path.name} → {target_folder}")

