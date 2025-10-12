from flask import Flask, render_template, request, redirect, url_for, session
import joblib
import uuid
from datetime import datetime
from flask import send_file
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io


app = Flask(__name__)
app.secret_key = "your_secret_key"

# Load your trained model
model = joblib.load("final_rf_model.pkl")

# Store patient reports in memory (or DB later)
patient_reports = {}

# Landing Page
@app.route("/")
def home():
    return render_template("index.html")

# Login Page
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        # Simple admin login (for rural lab use)
        if username == "admin" and password == "1234":
            session["user"] = username
            return redirect(url_for("patient"))
        else:
            return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")

# Patient Details Page
@app.route("/patient", methods=["GET", "POST"])
def patient():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        patient_id = str(uuid.uuid4())[:8]
        session["patient"] = {
            "id": patient_id,
            "name": request.form["name"],
            "age": request.form["age"],
            "dob": request.form["dob"],
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        return redirect(url_for("predict"))

    return render_template("patient.html")

# Prediction Input Page
@app.route("/input", methods=["GET", "POST"])
def predict():
    if "user" not in session or "patient" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        age = float(request.form["age"])
        creatinine = float(request.form["creatinine"])
        bun = float(request.form["bun"])
        diabetes = int(request.form["diabetes"])
        hypertension = int(request.form["hypertension"])
        gfr = float(request.form["gfr"])
        urine_output = float(request.form["urine_output"])

        # Make prediction
        features = [[age, creatinine, bun, diabetes, hypertension, gfr, urine_output]]
        prediction = model.predict(features)[0]

        result = "CKD Detected" if prediction == 1 else "No CKD"

        # Save report
        patient = session["patient"]
        report = {
            "id": patient["id"],
            "name": patient["name"],
            "age": patient["age"],
            "dob": patient["dob"],
            "date": patient["date"],
            "creatinine": creatinine,
            "bun": bun,
            "diabetes": diabetes,
            "hypertension": hypertension,
            "gfr": gfr,
            "urine_output": urine_output,
            "result": result
        }

        patient_reports[patient["id"]] = report
        session["last_report"] = report

        return redirect(url_for("result"))

    return render_template("input.html")

# Result Page
@app.route("/result")
def result():
    if "last_report" not in session:
        return redirect(url_for("predict"))

    return render_template("result.html", report=session["last_report"])

# History Page
@app.route("/history")
def history():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("history.html", reports=patient_reports.values())
@app.route("/download/<patient_id>")
def download_report(patient_id):
    if patient_id not in patient_reports:
        return "Report not found"

    report = patient_reports[patient_id]

    # Create a PDF in memory
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setFont("Helvetica", 12)

    c.drawString(100, 750, "Chronic Kidney Disease Report")
    c.line(100, 747, 400, 747)

    c.drawString(100, 720, f"Patient ID: {report['id']}")
    c.drawString(100, 700, f"Name: {report['name']}")
    c.drawString(100, 680, f"Age: {report['age']}")
    c.drawString(100, 660, f"DOB: {report['dob']}")
    c.drawString(100, 640, f"Date: {report['date']}")

    c.drawString(100, 600, f"Creatinine: {report['creatinine']}")
    c.drawString(100, 580, f"BUN: {report['bun']}")
    c.drawString(100, 560, f"Diabetes: {'Yes' if report['diabetes'] else 'No'}")
    c.drawString(100, 540, f"Hypertension: {'Yes' if report['hypertension'] else 'No'}")
    c.drawString(100, 520, f"GFR: {report['gfr']}")
    c.drawString(100, 500, f"Urine Output: {report['urine_output']}")

    c.setFont("Helvetica-Bold", 14)
    c.drawString(100, 460, f"Prediction Result: {report['result']}")

    c.save()
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name=f"report_{report['name']}.pdf", mimetype="application/pdf")

# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=True)
