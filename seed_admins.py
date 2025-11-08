import sqlite3
from werkzeug.security import generate_password_hash
from datetime import datetime

def seed():
    conn = sqlite3.connect("smart_citizen.db")
    c = conn.cursor()

    # 38 Tamil Nadu districts
    districts = [
        "Ariyalur", "Chengalpattu", "Chennai", "Coimbatore", "Cuddalore", "Dharmapuri",
        "Dindigul", "Erode", "Kallakurichi", "Kancheepuram", "Karur", "Krishnagiri",
        "Madurai", "Mayiladuthurai", "Nagapattinam", "Namakkal", "Nilgiris", "Perambalur",
        "Pudukkottai", "Ramanathapuram", "Ranipet", "Salem", "Sivagangai", "Tenkasi",
        "Thanjavur", "Theni", "Thoothukudi", "Tiruchirappalli", "Tirunelveli",
        "Tirupathur", "Tiruppur", "Tiruvallur", "Tiruvannamalai", "Tiruvarur",
        "Vellore", "Viluppuram", "Virudhunagar", "Kanyakumari"
    ]

    password_hash = generate_password_hash("Admin@12345")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for dist in districts:
        admin_id = "admin_" + dist.lower().replace(" ", "")
        c.execute("""
            INSERT INTO admins (admin_id, password_hash, district, created_at)
            VALUES (?, ?, ?, ?)
        """, (admin_id, password_hash, dist, now))

    conn.commit()
    conn.close()
    print(f"✅ {len(districts)} admin accounts created successfully! Default password: Admin@12345")

if __name__ == "__main__":
    seed()
