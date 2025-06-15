from flask import Flask, request, render_template, redirect, url_for, send_file, jsonify
import Process2  # Importamos el archivo Process2.py como un módulo
import os
import Coo_to_Kml

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads' # Se usa rutas relativas
app.config['KML_FOLDER'] = 'kml_files'  # Se usa rutas relativas

#Ruta para la página principal (inicio)
@app.route('/')
def index():
    return render_template('index.html')

# Ruta para subir imagen y procesarla
@app.route('/upload', methods=['POST'])
def upload_image():
    try:
        file = request.files['file']
        if file and file.filename != '':
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
            file.save(filepath)
            
            # Usar funciones de Process2.py
            coordenadas = Process2.extraer_coordenadas_imagen(filepath)
            
            # Redirigir a edit_text con las coordenadas procesadas
            return render_template('edit_text.html', coordenadas=coordenadas)
    except Exception as e:
        print(f"Error during coordinate extraction: {e}")
        return redirect(url_for('edit_text') + '?error=true')

@app.route('/edit_text')
def edit_text():
    coordenadas = []  # Crea una lista vacía inicialmente
    if not coordenadas:
        coordenadas.append(["", ""])  # Agrega una fila vacía con dos entradas vacías
    return render_template("edit_text.html", coordenadas=coordenadas)

# Ruta para generar el archivo KML
@app.route('/generate_kml', methods=['POST'])
def generate_kml():
    tipo_coordenadas = request.form['tipo_coordenadas']    # 'utm' o 'geograficas'
    zona = request.form.get('zone')
    hemisferio = request.form.get('hemisferio')
    latitudes = request.form.getlist('latitud[]')
    longitudes = request.form.getlist('longitud[]')

    # Une las coordenadas
    raw_coords = list(zip(latitudes, longitudes))
    # Limpia/estandariza
    coordenadas = Coo_to_Kml.process_text_for_coordinates(raw_coords)
    # Convierte a geográficas si es necesario
    coordenadas_geograficas = Coo_to_Kml.convert_to_geographic(coordenadas, tipo_coordenadas, zona, hemisferio)
    # Genera el KML
    kml_path = Coo_to_Kml.create_kml(coordenadas_geograficas, os.path.join(app.config['KML_FOLDER'], "Polygon.kml"))
    return send_file(kml_path, as_attachment=True)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)