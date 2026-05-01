from flask import Flask, jsonify, request, render_template
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker
import os

app = Flask(__name__)

# =========================
# DATABASE CONFIG
# =========================
# Local XAMPP:
# DATABASE_URL = "mysql+pymysql://root:@localhost/shoe_inventory_db"

# Railway / online MySQL:
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:@localhost/shoe_inventory_db"
)

# Fix Railway mysql:// format into SQLAlchemy PyMySQL format
if DATABASE_URL.startswith("mysql://"):
    DATABASE_URL = DATABASE_URL.replace("mysql://", "mysql+pymysql://", 1)

engine = create_engine(DATABASE_URL)

Base = declarative_base()

Session = sessionmaker(bind=engine)


# =========================
# ORM MODEL
# =========================
class Shoe(Base):
    __tablename__ = "shoes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    brand = Column(String(100), nullable=False)
    model = Column(String(100), nullable=False)
    size = Column(Float, nullable=False)
    price = Column(Float, nullable=False, default=0)

    def to_dict(self):
        return {
            "id": self.id,
            "brand": self.brand,
            "model": self.model,
            "size": self.size,
            "price": self.price
        }


# Create table if it does not exist
Base.metadata.create_all(engine)


# =========================
# ROUTES
# =========================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/debug-db")
def debug_db():
    session = Session()

    try:
        shoes = session.query(Shoe).all()

        return jsonify({
            "message": "Database connected successfully",
            "count": len(shoes),
            "shoes": [shoe.to_dict() for shoe in shoes]
        })

    finally:
        session.close()


@app.route("/seed")
def seed_data():
    session = Session()

    try:
        existing_count = session.query(Shoe).count()

        if existing_count > 0:
            return jsonify({
                "message": "Sample data already exists",
                "count": existing_count
            })

        sample_shoes = [
            Shoe(brand="Nike", model="Air Max 270", size=42, price=7495),
            Shoe(brand="Adidas", model="Ultraboost", size=41, price=8995),
            Shoe(brand="Puma", model="RS-X", size=40, price=5295),
            Shoe(brand="New Balance", model="574 Core", size=43, price=5995),
            Shoe(brand="Converse", model="Chuck Taylor All Star", size=39, price=3295),
            Shoe(brand="Vans", model="Old Skool", size=40, price=3895),
            Shoe(brand="Reebok", model="Classic Leather", size=42, price=4595),
            Shoe(brand="ASICS", model="Gel-Kayano", size=44, price=7995)
        ]

        session.add_all(sample_shoes)
        session.commit()

        return jsonify({
            "message": "Sample shoes inserted successfully",
            "count": session.query(Shoe).count()
        })

    except Exception as e:
        session.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        session.close()


# GET all shoes
@app.route("/api/shoes", methods=["GET"])
def get_shoes():
    session = Session()

    try:
        shoes = session.query(Shoe).all()
        print("SHOE COUNT:", len(shoes))

        return jsonify([shoe.to_dict() for shoe in shoes])

    finally:
        session.close()


# GET one shoe
@app.route("/api/shoes/<int:shoe_id>", methods=["GET"])
def get_shoe(shoe_id):
    session = Session()

    try:
        shoe = session.query(Shoe).filter_by(id=shoe_id).first()

        if not shoe:
            return jsonify({"error": "Shoe not found"}), 404

        return jsonify(shoe.to_dict())

    finally:
        session.close()


# CREATE shoe
@app.route("/api/shoes", methods=["POST"])
def create_shoe():
    session = Session()

    try:
        data = request.get_json()

        print("Incoming data:", data)

        if (
            not data or
            not data.get("brand") or
            not data.get("model") or
            str(data.get("brand")).strip() == "" or
            str(data.get("model")).strip() == "" or
            "size" not in data
        ):
            return jsonify({"error": "Brand, model, and size are required"}), 400

        new_shoe = Shoe(
            brand=str(data["brand"]).strip(),
            model=str(data["model"]).strip(),
            size=float(data["size"]),
            price=float(data.get("price", 0))
        )

        session.add(new_shoe)
        session.commit()

        return jsonify(new_shoe.to_dict()), 201

    except ValueError:
        session.rollback()
        return jsonify({"error": "Size and price must be valid numbers"}), 400

    except Exception as e:
        session.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        session.close()


# UPDATE shoe
@app.route("/api/shoes/<int:shoe_id>", methods=["PUT"])
def update_shoe(shoe_id):
    session = Session()

    try:
        data = request.get_json()

        if not data:
            return jsonify({"error": "No data provided"}), 400

        shoe = session.query(Shoe).filter_by(id=shoe_id).first()

        if not shoe:
            return jsonify({"error": "Shoe not found"}), 404

        if "brand" in data:
            if str(data["brand"]).strip() == "":
                return jsonify({"error": "Brand cannot be empty"}), 400
            shoe.brand = str(data["brand"]).strip()

        if "model" in data:
            if str(data["model"]).strip() == "":
                return jsonify({"error": "Model cannot be empty"}), 400
            shoe.model = str(data["model"]).strip()

        if "size" in data:
            shoe.size = float(data["size"])

        if "price" in data:
            shoe.price = float(data["price"])

        session.commit()

        return jsonify(shoe.to_dict())

    except ValueError:
        session.rollback()
        return jsonify({"error": "Size and price must be valid numbers"}), 400

    except Exception as e:
        session.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        session.close()


# DELETE shoe
@app.route("/api/shoes/<int:shoe_id>", methods=["DELETE"])
def delete_shoe(shoe_id):
    session = Session()

    try:
        shoe = session.query(Shoe).filter_by(id=shoe_id).first()

        if not shoe:
            return jsonify({"error": "Shoe not found"}), 404

        session.delete(shoe)
        session.commit()

        return jsonify({"message": "Shoe deleted"})

    except Exception as e:
        session.rollback()
        return jsonify({"error": str(e)}), 500

    finally:
        session.close()


# =========================
# RUN SERVER
# =========================
if __name__ == "__main__":
    app.run(debug=True)