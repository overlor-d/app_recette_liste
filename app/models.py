from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Table d'association recettes <-> ingrédients
recipe_ingredients = db.Table(
    "recipe_ingredients",
    db.Column("recipe_id", db.Integer, db.ForeignKey("recipe.id"), primary_key=True),
    db.Column("ingredient_id", db.Integer, db.ForeignKey("ingredient.id"), primary_key=True),
)

class Ingredient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False, index=True)
    image_filename = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def image_url(self):
        if self.image_filename:
            return f"/uploads/ingredients/{self.image_filename}"
        return "/static/img/placeholder-ingredient.png"

class Recipe(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False, index=True)
    instructions = db.Column(db.Text, nullable=True)
    image_filename = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    ingredients = db.relationship(
        "Ingredient",
        secondary=recipe_ingredients,
        lazy="joined",
        backref=db.backref("recipes", lazy=True),
    )

    def image_url(self):
        if self.image_filename:
            return f"/uploads/recipes/{self.image_filename}"
        return "/static/img/placeholder-recipe.png"

def seed_if_empty():
    """Remplir un peu de données pour tester si DB vide."""
    if not Ingredient.query.first():
        base = [
            Ingredient(name="Tomate"),
            Ingredient(name="Oignon"),
            Ingredient(name="Ail"),
            Ingredient(name="Piment"),
            Ingredient(name="Basilic"),
            Ingredient(name="Olive"),
        ]
        db.session.add_all(base)
        db.session.commit()
