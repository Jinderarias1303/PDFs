import os
import json
import pdfplumber
import pandas as pd
import numpy as np
import re

def normalizar_nombre_columna(nombre, indice, seen_headers_temp):
    # Asegurarse de que el nombre sea una cadena
    if pd.isna(nombre) or nombre is None or str(nombre).strip() == '' or str(nombre).lower() == 'nan':
        base_name = f"columna_{indice}"
    else:
        nombre_limpio = str(nombre).strip()
        nombre_limpio = re.sub(r'\s+', '_', nombre_limpio) # Reemplazar espacios por _
        nombre_limpio = re.sub(r'[^\w_]', '', nombre_limpio) # Quitar caracteres no alfanuméricos excepto _
        nombre_limpio = nombre_limpio.lower()
        if not nombre_limpio: # Si después de limpiar queda vacío
            base_name = f"columna_{indice}"
        elif nombre_limpio[0].isdigit():
            base_name = f"col_{nombre_limpio}"
        else:
            base_name = nombre_limpio

    # Manejar nombres de columna duplicados
    if base_name in seen_headers_temp:
        count = seen_headers_temp[base_name]
        seen_headers_temp[base_name] += 1
        return f"{base_name}_{count}"
    else:
        seen_headers_temp[base_name] = 1
        return base_name

def detectar_indices_subsecciones(df):
    indices = []
    for idx, val in enumerate(df.iloc[:, 0]):
        # Patrón para A.1, B.2, etc. o A. INFORMACION, B. INFORMACION, etc.
        if pd.notna(val):
            val_str = str(val).strip()
            is_subsection_heading = re.match(r'^[A-Z](\.\d+)*\.\s', val_str)
            is_major_section_heading = re.match(r'^[A-Z]\.\s+INFORMACI[OÓ]N\s+', val_str, re.IGNORECASE)

            if is_subsection_heading or is_major_section_heading:
                indices.append(idx)
    return indices


def inferir_headers_y_datos(df_raw):
    # Paso 1: Identificar las filas que podrían ser encabezados
    potential_header_rows = []
    for idx in range(len(df_raw)):
        row = df_raw.iloc[idx]
        non_na_count = row.dropna().shape[0]
        
        # Consideramos una fila como potencial encabezado si tiene al menos 2 valores no nulos
        # y no es completamente numérica (para evitar filas de datos que parecen encabezados)
        # O si es la primera fila y tiene al menos 1 valor no nulo
        if non_na_count > 1 or (idx == 0 and non_na_count > 0):
            # Verificar si la mayoría de los valores son strings y no números puros
            def es_numero(val):
                try:
                    float(str(val).replace(',', '.'))
                    return True
                except:
                    return False
            is_text_heavy = sum(1 for val in row.dropna() if not es_numero(val)) > (non_na_count / 2)
            if is_text_heavy or (idx == 0 and non_na_count > 0): # Priorizar filas con texto o la primera fila
                potential_header_rows.append(idx)

    # Si no se encuentran filas candidatas, no hay encabezados claros, retornar DataFrames vacíos.
    if not potential_header_rows:
        return pd.DataFrame(), pd.DataFrame()

    # Paso 2: Seleccionar la mejor fila de encabezados
    best_header_row_idx = -1
    max_non_na_values = -1
    for idx in potential_header_rows:
        current_non_na_count = df_raw.iloc[idx].dropna().shape[0]
        if current_non_na_count > max_non_na_values:
            max_non_na_values = current_non_na_count
            best_header_row_idx = idx
    
    if best_header_row_idx == -1: # Debería estar cubierto por la comprobación inicial, pero por seguridad
        best_header_row_idx = potential_header_rows[0]

    headers_raw = df_raw.iloc[best_header_row_idx].astype(str).tolist()
    
    normalized_headers = []
    seen_headers_temp = {} # Un diccionario temporal para manejar duplicados dentro de esta tabla
    
    for i, h_val in enumerate(headers_raw):
        # Limpiar saltos de línea y espacios extra
        cleaned_h_val = str(h_val).replace('\n', ' ').strip()
        
        # Usar normalizar_nombre_columna con el diccionario temporal
        normalized_name = normalizar_nombre_columna(cleaned_h_val, i, seen_headers_temp)
        normalized_headers.append(normalized_name)

    data_df = df_raw.iloc[best_header_row_idx + 1:].copy()

    # Asegurarse de que el número de columnas coincida
    if len(normalized_headers) == data_df.shape[1]:
        data_df.columns = normalized_headers
    else:
        print(f"Advertencia: El número de cabeceras inferidas ({len(normalized_headers)}) no coincide con las columnas de datos ({data_df.shape[1]}).")
        # Si hay un desajuste, intentar realinear o usar nombres genéricos para el resto.
        # Aquí la estrategia es rellenar o truncar los encabezados para que coincidan con las columnas.
        new_cols = []
        for i in range(data_df.shape[1]):
            if i < len(normalized_headers):
                new_cols.append(normalized_headers[i])
            else:
                # Si hay más columnas de datos que encabezados, asignar nombres genéricos
                new_cols.append(normalizar_nombre_columna(None, i, seen_headers_temp))
        data_df.columns = new_cols
        
    data_df = data_df.dropna(axis=1, how='all') # Eliminar columnas completamente vacías
    data_df = data_df.dropna(axis=0, how='all') # Eliminar filas completamente vacías

    return data_df, df_raw.iloc[best_header_row_idx:best_header_row_idx+1] # Devolver la fila de encabezado original


def leer_pdfs_y_guardar_json(directorio_pdfs, carpeta_salida_json):
    if not os.path.isdir(directorio_pdfs):
        print(f"Error: El directorio '{directorio_pdfs}' no existe.")
        return

    if not os.path.exists(carpeta_salida_json):
        os.makedirs(carpeta_salida_json)

    for nombre_archivo in os.listdir(directorio_pdfs):
        if nombre_archivo.lower().endswith(".pdf"):
            ruta_completa_pdf = os.path.join(directorio_pdfs, nombre_archivo)
            document_data = {
                "file_name": nombre_archivo,
                "tables": []
            }

            try:
                with pdfplumber.open(ruta_completa_pdf) as pdf:
                    for pagina_num, page in enumerate(pdf.pages):
                        table_settings = {
                            "vertical_strategy": "lines",
                            "horizontal_strategy": "lines",
                            "snap_tolerance": 3,
                            "join_tolerance": 3,
                            "edge_min_length": 3,
                            "min_words_vertical": 1,
                            "min_words_horizontal": 1
                        }
                        tables_on_page = page.extract_tables(table_settings=table_settings)
                        
                        if tables_on_page:
                            for i, table_data in enumerate(tables_on_page):
                                if table_data:
                                    df_raw = pd.DataFrame(table_data)
                                    print(f"\nTabla cruda extraída de {nombre_archivo} página {pagina_num+1} tabla {i+1} (primeras filas):")
                                    print(df_raw.head(10))
                                    df_raw = df_raw.replace(r'^\s*$', np.nan, regex=True)
                                    df_raw = df_raw.dropna(how='all') # Eliminar filas completamente vacías del DataFrame crudo inicialmente
                                    
                                    if not df_raw.empty:
                                        # --- NUEVO: Detectar posibles inicios de subtablas por patrones en la primera columna ---
                                        def es_inicio_subtabla(valor):
                                            if pd.isna(valor):
                                                return False
                                            val = str(valor).strip()
                                            # Números romanos (I, II, III, IV, V, ...)
                                            if re.match(r'^(M{0,4}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3}))$', val, re.IGNORECASE) and len(val) > 0:
                                                return True
                                            # Letras solas (A, B, C, ...)
                                            if re.match(r'^[A-Z]$', val):
                                                return True
                                            # Subíndices tipo B.1, B.2, etc.
                                            if re.match(r'^[A-Z](\.\d+)+$', val):
                                                return True
                                            # Títulos tipo "A. INFORMACION", "B. INFORMACION"
                                            if re.match(r'^[A-Z]\.\s+.+', val):
                                                return True
                                            return False
                                        indices_subtablas = []
                                        for idx, val in enumerate(df_raw.iloc[:, 0]):
                                            if es_inicio_subtabla(val):
                                                indices_subtablas.append(idx)
                                        if not indices_subtablas:
                                            indices_subtablas = [0]
                                        indices_subtablas.append(len(df_raw))
                                        # --- FIN NUEVO ---
                                        for j in range(len(indices_subtablas) - 1):
                                            start_row, end_row = indices_subtablas[j], indices_subtablas[j+1]
                                            sub_df_raw = df_raw.iloc[start_row:end_row].reset_index(drop=True)
                                            # --- NUEVO: Eliminar filas institucionales y de 'Página X' antes de buscar encabezados ---
                                            claves_ignorar = [
                                                'finagro', 'guia soporte', 'proyectos productivos agropecuarios y rurales',
                                                'versión', 'codigo', 'sin-for', 'página'
                                            ]
                                            while sub_df_raw.shape[0] > 0:
                                                fila_texto = ' '.join([str(x).lower() for x in sub_df_raw.iloc[0] if pd.notna(x)]).strip()
                                                if any(clave in fila_texto for clave in claves_ignorar):
                                                    sub_df_raw = sub_df_raw.iloc[1:].reset_index(drop=True)
                                                else:
                                                    break
                                            if sub_df_raw.empty or sub_df_raw.shape[1] < 1:
                                                continue
                                            # --- NUEVO: Buscar encabezado real y título ---
                                            header_row_idx = None
                                            for idx, row in sub_df_raw.iterrows():
                                                non_empty = sum([1 for x in row if pd.notna(x) and str(x).strip() != ''])
                                                if non_empty >= 2:
                                                    header_row_idx = idx
                                                    break
                                            if header_row_idx is None:
                                                continue  # No se encontró encabezado válido
                                            # Guardar título si hay filas antes del encabezado
                                            title_candidate = None
                                            if header_row_idx > 0:
                                                title_candidate = ' '.join([str(x).strip() for x in sub_df_raw.iloc[0:header_row_idx, 0] if pd.notna(x) and str(x).strip() != ''])
                                            else:
                                                title_candidate = str(sub_df_raw.iloc[header_row_idx, 0]).strip() if pd.notna(sub_df_raw.iloc[header_row_idx, 0]) else f"Tabla_{pagina_num+1}_{i+1}_{j+1}"
                                            # Encontrar el primer índice no vacío en la fila de encabezado
                                            header_row = sub_df_raw.iloc[header_row_idx]
                                            first_non_empty_idx = None
                                            for idx, val in enumerate(header_row):
                                                if pd.notna(val) and str(val).strip() != '':
                                                    first_non_empty_idx = idx
                                                    break
                                            if first_non_empty_idx is None:
                                                continue  # No hay encabezado válido
                                            # Crear encabezado desplazado
                                            header = []
                                            for idx in range(first_non_empty_idx, len(header_row)):
                                                val = header_row.iloc[idx]
                                                if pd.notna(val) and str(val).strip() != '':
                                                    header.append(str(val).strip())
                                                else:
                                                    header.append(f"columna_{len(header)+1}")
                                            # Crear datos desplazados
                                            data = sub_df_raw.iloc[header_row_idx+1:].reset_index(drop=True)
                                            datos_limpios = []
                                            for _, row in data.iterrows():
                                                # Ajustar la longitud de la fila para que coincida con el encabezado
                                                valores = list(row)
                                                if len(valores) < len(header):
                                                    valores += [''] * (len(header) - len(valores))
                                                elif len(valores) > len(header):
                                                    valores = valores[:len(header)]
                                                # Desplazar los datos para alinearlos con el encabezado
                                                valores_desplazados = valores[first_non_empty_idx:first_non_empty_idx+len(header)]
                                                if len(valores_desplazados) < len(header):
                                                    valores_desplazados += [''] * (len(header) - len(valores_desplazados))
                                                fila = {}
                                                for idx, nombre_col in enumerate(header):
                                                    valor = valores_desplazados[idx]
                                                    if pd.notna(valor) and str(valor).strip() != '' and str(valor).strip().lower() != 'nan':
                                                        fila[nombre_col] = str(valor).strip()
                                                if fila:
                                                    datos_limpios.append(fila)
                                            # El filtro de palabras clave solo se aplica a tablas institucionales, no a tablas de datos normales
                                            encabezado_institucional_claves = [
                                                'finagro', 'guia soporte', 'proyectos productivos agropecuarios y rurales',
                                                'versión', 'codigo', 'sin-for', 'página'
                                            ]
                                            primera_fila = ' '.join([str(x).lower() for x in sub_df_raw.iloc[header_row_idx] if pd.notna(x)]).strip()
                                            if any(clave in primera_fila for clave in encabezado_institucional_claves):
                                                continue
                                            # Guardar SIEMPRE la tabla, aunque datos_limpios esté vacío
                                            document_data["tables"].append({
                                                "page": pagina_num + 1,
                                                "table_index_on_page": i + 1,
                                                "title_candidate": title_candidate,
                                                "header_row_detected": [h for h in header],
                                                "data": datos_limpios
                                            })
                                            continue
                                            # --- FIN NUEVO ---

                nombre_base = os.path.splitext(nombre_archivo)[0]
                archivo_json = os.path.join(carpeta_salida_json, f"{nombre_base}.json")
                with open(archivo_json, 'w', encoding='utf-8') as f:
                    json.dump(document_data, f, ensure_ascii=False, indent=2)
                print(f"Procesado: {nombre_archivo} ({len(document_data['tables'])} tablas extraídas). Guardado en {archivo_json}")

            except Exception as e:
                print(f"Error al procesar '{nombre_archivo}': {e}")
                nombre_base = os.path.splitext(nombre_archivo)[0]
                archivo_json = os.path.join(carpeta_salida_json, f"{nombre_base}_error.json")
                documento_error = {
                    "archivo_pdf": nombre_archivo,
                    "error": str(e),
                    "fecha_procesamiento": pd.Timestamp.now().isoformat()
                }
                with open(archivo_json, 'w', encoding='utf-8') as f:
                    json.dump(documento_error, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    directorio_de_mis_pdfs = "pdfs_por_leer"
    carpeta_json_salida = "jsons_por_pdf"

    if not os.path.exists(directorio_de_mis_pdfs):
        os.makedirs(directorio_de_mis_pdfs)
        print(f"Directorio '{directorio_de_mis_pdfs}' creado. Por favor, coloca tus archivos PDF aquí.")

    leer_pdfs_y_guardar_json(directorio_de_mis_pdfs, carpeta_json_salida)