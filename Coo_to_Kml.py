import re
from collections import Counter
from pyproj import Proj, transform
import simplekml

def process_text_for_coordinates(texto_extraido):
    """
    Extrae coordenadas de un texto plano o de una lista de pares ya estructurados.
    No realiza ningún tipo de limpieza adicional sobre las coordenadas.
    Retorna lista de pares [['Este','Norte'], ...] o [['Lat','Lon'], ...].
    """
    # Permite que texto_extraido sea str (texto plano) o lista de pares (list/tuple)
    lineas = texto_extraido.splitlines() if isinstance(texto_extraido, str) else texto_extraido
    coordenadas = []
    for linea in lineas:
        if isinstance(linea, (list, tuple)):
            # Ya vienen como pares de coordenadas, se añaden tal cual
            if len(linea) == 2:
                coordenadas.append([linea[0], linea[1]])
        else:
            # Si es texto, extraer solo si hay exactamente dos números (evita procesar líneas incompletas)
            linea = str(linea).strip()
            if not linea:
                continue
            match = re.findall(r"[-+]?\d*\.\d+|\d+", linea)
            if len(match) == 2:
                coordenadas.append([match[0], match[1]])
    return coordenadas

def convert_to_geographic(coordenadas, tipo_coordenadas, zona=None, hemisferio=None):
    """
    Convierte una lista de coordenadas a geográficas si están en UTM.
    Si ya están en geográficas, las devuelve igual (lat, lon).
    """
    coordenadas_geograficas = []
    if tipo_coordenadas == 'utm' and zona and hemisferio:
        # Cuidado con el orden de salida de pyproj.transform
        if hemisferio.upper() == 'N':
            proj_utm = Proj(proj='utm', zone=int(zona), ellps='WGS84', south=False)
        elif hemisferio.upper() == 'S':
            proj_utm = Proj(proj='utm', zone=int(zona), ellps='WGS84', south=True)
        else:
            raise ValueError("Hemisferio no válido. Usa 'N' o 'S'.")
        proj_wgs84 = Proj(proj='latlong', datum='WGS84')
        for coord in coordenadas:
            este = float(coord[0])
            norte = float(coord[1])
            lon, lat = transform(proj_utm, proj_wgs84, este, norte)
            coordenadas_geograficas.append((lon, lat))
    else:
        # Ya están en formato geográfico: lat, lon o lon, lat
        for coord in coordenadas:
            # Puedes ajustar aquí si tus columnas vienen como [Lat, Lon] o [Lon, Lat]
            lat = float(coord[0])
            lon = float(coord[1])
            coordenadas_geograficas.append((lon, lat))
    return coordenadas_geograficas

def create_kml(coordenadas_geograficas, output_path="Polygon.kml"):
    """
    Genera un archivo KML que contiene:
    - Un polígono con las coordenadas dadas (cerrando el área).
    - Un punto ("Placemark") para cada coordenada, numerado y etiquetado.
    """
    kml = simplekml.Kml()
    if not coordenadas_geograficas:
        raise ValueError("No hay coordenadas para crear el KML.")

    # Crear polígono (área)
    poligono = kml.newpolygon(name="Área extraída")
    # Se cierra el polígono repitiendo el primer punto al final
    poligono.outerboundaryis = list(coordenadas_geograficas) + [coordenadas_geograficas[0]]
    poligono.style.polystyle.color = "7d00ff00"  # Verde translúcido

    # Crear placemarks para cada punto
    for idx, (lon, lat) in enumerate(coordenadas_geograficas, 1):
        punto = kml.newpoint(
            name=f"P {idx}",
            coords=[(lon, lat)]
        )
        punto.style.iconstyle.icon.href = "http://maps.google.com/mapfiles/kml/paddle/red-circle.png"
        punto.style.labelstyle.color = simplekml.Color.yellow  # Etiqueta roja

    kml.save(output_path)
    return output_path
