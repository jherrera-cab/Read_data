import os
import pandas as pd
from datetime import datetime

path_root = {"Bogota" :r'Z:\2. Equipo Bogotá',
             "Cali": r'Z:\3 Equipo Cali'
             }
info_folders = []
directories = {}

for team, path in path_root.items():
    with os.scandir(path) as entries:
        for folder in entries:
            if folder.is_dir():
                directories[folder.name] = folder.path
            else:
                print(folder)
                info_metadata = folder.stat()
                row = {
                    folder, 
                    info_metadata.st_size, 
                    datetime.fromtimestamp(info_metadata.st_ctime).strftime('%Y-%m-%d %H:%M:%S'), 
                    datetime.fromtimestamp(info_metadata.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                    }
                info_folders.append(row)
                
print(directories[0])
df = pd.DataFrame(info_folders, columns=['Folder', 'Size_bytes', 'Creation_date', 'Modification_date'])
df.to_excel(r"C:\Users\jherrera\Desktop\info_folders.xlsx", index=False)