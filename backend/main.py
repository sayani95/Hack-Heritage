from flask import Flask, jsonify, request
from pymongo import MongoClient
from flask_cors import CORS
from datetime import datetime

# --- Create a SINGLE Flask App ---
app = Flask(__name__)
CORS(app)

# --- Database Connection (created once) ---
client = MongoClient("mongodb://127.0.0.1:27017")
db = client["Envix"]

# --- API Endpoints ---

@app.route("/data")
def get_data():
    data = list(db.category.find({}))
    formatted = []
    for d in data:
        formatted.append({
            "latitude": float(d.get("latitude", 0)),
            "longitude": float(d.get("longitude", 0)),
            "type": d.get("info", "")
        })
    return jsonify(formatted)

@app.route("/dashboard_stats")
def dashboard_stats():
    # ... (existing code is unchanged) ...
    pipeline_students = [{"$group": {"_id": None, "total": {"$sum": "$students_educated"}}}]
    result_students = list(db.institutes.aggregate(pipeline_students))
    total_students = result_students[0]["total"] if result_students else 0
    total_ngos = db.ngos.count_documents({})
    total_volunteers = db.volunteers.count_documents({})
    now = datetime.now()
    month_start = datetime(now.year, now.month, 1)
    if now.month == 12:
        month_end = datetime(now.year + 1, 1, 1)
    else:
        month_end = datetime(now.year, now.month + 1, 1)
    pipeline_meals = [
        {"$match": {"date": {"$gte": month_start, "$lt": month_end}}},
        {"$group": {"_id": None, "total": {"$sum": "$count"}}}
    ]
    result_meals = list(db.meal_track.aggregate(pipeline_meals))
    total_meals = result_meals[0]["total"] if result_meals else 0
    return jsonify({
        "students": total_students,
        "ngos": total_ngos,
        "volunteers": total_volunteers,
        "meals": total_meals,
        "currentMonth": now.strftime("%B %Y")
    })

@app.route("/volunteers")
def get_volunteers():
    volunteers = list(db.volunteers.find({}, {"_id": 0}))
    return jsonify(volunteers)

@app.route("/ngos")
def get_ngos():
    ngos = list(db.ngos.find({}, {"_id": 0}))
    return jsonify(ngos)

@app.route("/register_volunteer", methods=["POST"])
def register_volunteer():
    try:
        data = request.get_json()
        if not data or not data.get("fullName") or not data.get("email"):
            return jsonify({"error": "Full Name and Email are required."}), 400
        if db.volunteers.find_one({"email": data["email"]}):
            return jsonify({"error": "A volunteer with this email already exists."}), 409
        volunteer_document = {
            "fullName": data.get("fullName"),
            "email": data.get("email"),
            "phone": data.get("phone", ""),
            "address": data.get("address", ""),
            "interests": data.get("interests", []),
            "availability": data.get("availability", "weekends"),
            "registered_on": datetime.now()
        }
        db.volunteers.insert_one(volunteer_document)
        return jsonify({"message": "Volunteer registered successfully!"}), 201
    except Exception as e:
        print(f"Error in /register_volunteer: {e}")
        return jsonify({"error": "An internal server error occurred."}), 500

# --- NEW ENDPOINT FOR NGO REGISTRATION ---
@app.route("/register_ngo", methods=["POST"])
def register_ngo():
    try:
        # 1. Get the JSON data sent from the React form
        data = request.get_json()

        # 2. Basic Validation: Check for required fields
        if not data or not data.get("ngoName") or not data.get("regId") or not data.get("email"):
            return jsonify({"error": "NGO Name, Registration ID, and Email are required."}), 400

        # Check if an NGO with this Registration ID already exists to prevent duplicates
        if db.ngos.find_one({"regId": data["regId"]}):
            return jsonify({"error": "An NGO with this Registration ID already exists."}), 409

        # 3. Prepare the document to be inserted into MongoDB
        ngo_document = {
            "ngoName": data.get("ngoName"),
            "regId": data.get("regId"),
            "contactPerson": data.get("contactPerson", ""),
            "email": data.get("email"),
            "contactNumber": data.get("contactNumber", ""),
            "address": data.get("address", ""),  # Your React code correctly maps 'operationArea' to 'address'
            "focusAreas": data.get("focusAreas", []), # Your React code correctly turns the string into an array
            "description": data.get("description", ""),
            "registered_on": datetime.now(),
            "is_verified": False # Add a verification status flag
        }

        # 4. Insert the document into the 'ngos' collection
        db.ngos.insert_one(ngo_document)

        # 5. Send a success response back to the React app
        return jsonify({"message": "NGO submitted for verification successfully!"}), 201

    except Exception as e:
        print(f"Error in /register_ngo: {e}")
        return jsonify({"error": "An internal server error occurred."}), 500


# --- Run the single app ---
if __name__ == "__main__":
    app.run(debug=True, port=5000)
