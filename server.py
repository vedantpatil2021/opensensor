from flask import Flask, render_template_string, request, redirect
import csv
import os

app = Flask(__name__)

lat = 0.0
lon = 0.0
csv_file = 'coordinates.csv'

@app.route('/')
def index():
    return render_template_string('''
<!DOCTYPE html>
<html>
<head>
    <title>GPS Tracker</title>
</head>
<body>
    <h2>Current Location</h2>
    <p>Latitude: {{ lat }}</p>
    <p>Longitude: {{ lon }}</p>
    
    <h2>Update Location</h2>
    <form method="POST" action="/update">
        <label>Latitude:</label><br>
        <input type="number" step="any" name="lat" required><br><br>
        <label>Longitude:</label><br>
        <input type="number" step="any" name="lon" required><br><br>
        <input type="submit" value="Update Location">
    </form>
</body>
</html>
    ''', lat=lat, lon=lon)

@app.route('/update', methods=['POST'])
def update():
    global lat, lon
    lat = float(request.form['lat'])
    lon = float(request.form['lon'])

    # Write to coordinates.csv (overwrite mode, no headers)
    with open(csv_file, 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([lat, lon])

    return redirect('/')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=9000, debug=True)
