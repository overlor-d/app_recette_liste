from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint

db = SQLAlchemy()

# Table d'association recettes <-> ingrédients
recipe_ingredients = db.Table(
    "recipe_ingredients",
    db.Column("recipe_id", db.Integer, db.ForeignKey("recipe.id"), primary_key=True),
    db.Column("ingredient_id", db.Integer, db.ForeignKey("ingredient.id"), primary_key=True),
)

class RecipeIngredient(db.Model):
    __tablename__ = "recipe_ingredient"
    recipe_id = db.Column(db.Integer, db.ForeignKey("recipe.id"), primary_key=True)
    ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredient.id"), primary_key=True)
    # quantité facultative mais >= 0 si renseignée
    quantity = db.Column(db.Float, nullable=True)
    __table_args__ = (
        CheckConstraint("quantity IS NULL OR quantity >= 0", name="ck_quantity_non_negative"),
    )

class Ingredient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False, index=True)
    image_filename = db.Column(db.String(255), nullable=True)
    # "kg" ou "piece"
    unit = db.Column(db.String(10), nullable=False, default="piece")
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

    # relation via modèle association
    recipe_ingredients = db.relationship(
        "RecipeIngredient",
        lazy="joined",
        cascade="all, delete-orphan",
        backref="recipe",
    )
    ingredients = db.relationship(
        "Ingredient",
        secondary="recipe_ingredient",
        viewonly=True,
        lazy="joined",
    )

    def image_url(self):
        if self.image_filename:
            return f"/uploads/recipes/{self.image_filename}"
        return "/static/img/placeholder-recipe.png"

def seed_if_empty():
    if not Ingredient.query.first():
        base = [
            Ingredient(name="Tomate", unit="kg"),
            Ingredient(name="Oignon", unit="piece"),
            Ingredient(name="Ail", unit="piece"),
            Ingredient(name="Piment", unit="piece"),
            Ingredient(name="Basilic", unit="piece"),
            Ingredient(name="Olive", unit="kg"),
        ]
        db.session.add_all(base)
        db.session.commit()

class ShoppingList(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    recipes = db.relationship("ShoppingListRecipe", back_populates="shopping_list", cascade="all, delete-orphan")
    items = db.relationship("ShoppingListItem", back_populates="shopping_list", cascade="all, delete-orphan")


class ShoppingListRecipe(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    shopping_list_id = db.Column(db.Integer, db.ForeignKey("shopping_list.id"), nullable=False)
    recipe_id = db.Column(db.Integer, db.ForeignKey("recipe.id"), nullable=False)

    shopping_list = db.relationship("ShoppingList", back_populates="recipes")
    recipe = db.relationship("Recipe")


class ShoppingListItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    shopping_list_id = db.Column(db.Integer, db.ForeignKey("shopping_list.id"), nullable=False)
    ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredient.id"), nullable=False)
    checked = db.Column(db.Boolean, default=False)
    quantity = db.Column(db.Float, nullable=True)  # <-- NOUVEAU

    shopping_list = db.relationship("ShoppingList", back_populates="items")
    ingredient = db.relationship("Ingredient")

    __table_args__ = (
        CheckConstraint("quantity IS NULL OR quantity >= 0", name="ck_shopping_qty_non_negative"),
    )
    