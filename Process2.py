import cv2
import numpy as np
import pytesseract

# --- 1. Cargar imagen ---
def cargar_imagen(ruta):
    """
    Carga una imagen en escala de grises.
    """
    img = cv2.imread(ruta, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(f"No se encontró la imagen en la ruta: {ruta}")
    return img

# --- 2. Segmentar la tabla en filas usando morfología y proyección ---
def segmentar_filas_tabla(img):
    """
    Segmenta una imagen de tabla (con líneas horizontales blancas como separadores)
    y retorna una lista de subimágenes, cada una correspondiente a una fila de datos.
    """
    _, bin_img = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    suma_horizontal = np.sum(bin_img == 255, axis=1)
    umbral = bin_img.shape[1] * 0.8
    lineas_separadoras = np.where(suma_horizontal > umbral)[0]
    filas = []
    for i in range(len(lineas_separadoras) - 1):
        y_inicio = lineas_separadoras[i]
        y_fin = lineas_separadoras[i + 1]
        if (y_fin - y_inicio) > 10:
            fila_img = img[y_inicio+1 : y_fin, :]
            filas.append(fila_img)
    if not filas:
        filas = [img]
    return filas

# --- 3. Segmentar cada fila en columnas (coordenadas) ---
def segmentar_columnas_fila(fila_img, num_columnas=2):
    """
    Segmenta una fila de la tabla en columnas iguales (por defecto en 2).
    Devuelve una lista de subimágenes (una por coordenada).
    """
    alto, ancho = fila_img.shape
    ancho_col = ancho // num_columnas
    columnas = []
    for i in range(num_columnas):
        x_ini = i * ancho_col
        # Última columna toma todo el resto (por si el ancho no es exacto)
        x_fin = (i+1)*ancho_col if i < num_columnas-1 else ancho
        col_img = fila_img[:, x_ini:x_fin]
        columnas.append(col_img)
    return columnas

# --- 4. Aplicar OCR a una subimagen de coordenada ---
def ocr_coordenada(subimg):
    """
    Aplica OCR a una subimagen (de una sola coordenada) y retorna el número extraído como string.
    """
    # Preprocesamiento opcional: agrandar imagen y binarizar (mejora OCR)
    subimg = cv2.resize(subimg, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    _, subimg_bin = cv2.threshold(subimg, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Limitar solo a números y punto decimal
    config = '--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789.'
    texto = pytesseract.image_to_string(subimg_bin, config=config)
    texto = texto.strip().replace('\n', '').replace(' ', '')
    return texto

# --- 5. Pipeline principal ---
def extraer_coordenadas_imagen(ruta_img):
    """
    Proceso completo: carga imagen, segmenta filas y columnas, aplica OCR a cada coordenada.
    Retorna una lista de pares [(coordenada1, coordenada2), ...]
    """
    img = cargar_imagen(ruta_img)
    filas = segmentar_filas_tabla(img)
    print(f'[INFO] Filas de coordenadas detectadas: {len(filas)}')
    coordenadas = []
    for i, fila in enumerate(filas):
        columnas = segmentar_columnas_fila(fila, num_columnas=2)
        if len(columnas) == 2:
            X = ocr_coordenada(columnas[0])
            Y = ocr_coordenada(columnas[1])
            coordenadas.append((X, Y))
            #print(f'Fila {i+1}: X={X}, Y={Y}')
        else:
            print(f'[ADVERTENCIA] La fila {i+1} no pudo ser segmentada en dos columnas.')
    return coordenadas

# --- 6. Ejemplo de uso ---
if __name__ == '__main__':
    ruta_img = '/home/erickdelpiero/Documents/Projects/KML/uploads/Test2.png'
    pares_coordenadas = extraer_coordenadas_imagen(ruta_img)

    print('\nResultados finales (pares de coordenadas extraídas):')
    for idx, (X, Y) in enumerate(pares_coordenadas):
        print(f'X = {X}      Y = {Y}')
