from decimal import Decimal
from django.core.management.base import BaseCommand
from core.models import Category, Product


class Command(BaseCommand):
    help = "Seed KopeeMeet categories and menu products with image URLs."

    def handle(self, *args, **options):
        coffee_cat, _ = Category.objects.get_or_create(name="Coffee")
        non_coffee_cat, _ = Category.objects.get_or_create(name="Non-Coffee")
        snacks_cat, _ = Category.objects.get_or_create(name="Snacks")

        products = [
            # Non-Coffee
            {
                "category": non_coffee_cat,
                "name": "Matcha Green Tea Latte",
                "price": Decimal("135.00"),
                "stock_quantity": 25,
                "description": "Refreshing handcrafted non-coffee beverage.",
                "image_url": "https://images.unsplash.com/photo-1536256263959-770b48d82b0a?auto=format&fit=crop&w=400&q=80",
            },
            {
                "category": non_coffee_cat,
                "name": "Iced Chocolate",
                "price": Decimal("115.00"),
                "stock_quantity": 25,
                "description": "Refreshing handcrafted non-coffee beverage.",
                "image_url": "https://images.unsplash.com/photo-1542990253-0d0f5be5f0ed?auto=format&fit=crop&w=400&q=80",
            },
            {
                "category": non_coffee_cat,
                "name": "Strawberry Milkshake",
                "price": Decimal("125.00"),
                "stock_quantity": 25,
                "description": "Refreshing handcrafted non-coffee beverage.",
                "image_url": "https://images.unsplash.com/photo-1579954115545-a95591f28bfc?auto=format&fit=crop&w=400&q=80",
            },
            {
                "category": non_coffee_cat,
                "name": "Taro Milk Tea",
                "price": Decimal("105.00"),
                "stock_quantity": 25,
                "description": "Refreshing handcrafted non-coffee beverage.",
                "image_url": "https://images.unsplash.com/photo-1558857563-b371033873b8?auto=format&fit=crop&w=400&q=80",
            },
            {
                "category": non_coffee_cat,
                "name": "Iced Matcha Latte",
                "price": Decimal("130.00"),
                "stock_quantity": 25,
                "description": "Refreshing handcrafted non-coffee beverage.",
                "image_url": "https://images.unsplash.com/photo-1515823064-d6e0c04616a7?auto=format&fit=crop&w=400&q=80",
            },
            # Snacks
            {
                "category": snacks_cat,
                "name": "Chocolate Chip Cookie",
                "price": Decimal("65.00"),
                "stock_quantity": 20,
                "description": "Freshly baked pastry paired for your coffee break.",
                "image_url": "https://images.unsplash.com/photo-1499636136210-6f4ee915583e?auto=format&fit=crop&w=400&q=80",
            },
            {
                "category": snacks_cat,
                "name": "Blueberry Muffin",
                "price": Decimal("85.00"),
                "stock_quantity": 20,
                "description": "Freshly baked pastry paired for your coffee.",
                "image_url": "https://images.unsplash.com/photo-1607958996333-41aef7caefaa?auto=format&fit=crop&w=400&q=80",
            },
            {
                "category": snacks_cat,
                "name": "Croissant",
                "price": Decimal("75.00"),
                "stock_quantity": 20,
                "description": "Freshly baked pastry paired for your coffee break.",
                "image_url": "https://images.unsplash.com/photo-1555507036-ab1f4038808a?auto=format&fit=crop&w=400&q=80",
            },
            {
                "category": snacks_cat,
                "name": "Grilled Cheese Sandwich",
                "price": Decimal("110.00"),
                "stock_quantity": 20,
                "description": "Freshly baked pastry paired for your coffee break.",
                "image_url": "https://images.unsplash.com/photo-1528735602780-2552fd46c7af?auto=format&fit=crop&w=400&q=80",
            },
            {
                "category": snacks_cat,
                "name": "Butter Croissant",
                "price": Decimal("85.00"),
                "stock_quantity": 20,
                "description": "Freshly baked pastry paired for your coffee.",
                "image_url": "https://images.unsplash.com/photo-1530610476181-d83430b64dcd?auto=format&fit=crop&w=400&q=80",
            },
        ]

        for item in products:
            name = item.pop("name")
            Product.objects.update_or_create(name=name, defaults=item)

        self.stdout.write(self.style.SUCCESS("Seeded KopeeMeet menu products and images."))