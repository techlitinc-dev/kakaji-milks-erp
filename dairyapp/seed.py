from decimal import Decimal

from django.db.models import Q


DEFAULT_CATEGORIES = [
    ('Raw Materials', 'RAW_MATERIAL', 'Milk and manufacturing inputs'),
    ('Fresh Milk', 'FINISHED_GOOD', 'Pasteurized, toned, full-cream and flavored milk'),
    ('Cultured Products', 'FINISHED_GOOD', 'Curd, yogurt, lassi and probiotic drinks'),
    ('Butter & Ghee', 'FINISHED_GOOD', 'Butter, ghee and clarified butter'),
    ('Paneer & Cheese', 'FINISHED_GOOD', 'Paneer, cheese and cheese spreads'),
    ('Cream & Desserts', 'FINISHED_GOOD', 'Cream, ice cream and dairy desserts'),
    ('Powder & Ingredients', 'FINISHED_GOOD', 'Milk powder, whey and dairy ingredients'),
]

DEFAULT_PRODUCTS = [
    ('Raw Materials', 'Raw Milk', 'RM-MILK', 'LITER', '55.00', '0.00', '100.000', 1),
    ('Raw Materials', 'Milk Culture', 'RM-CULTURE', 'PIECE', '120.00', '0.00', '5.000', 180),
    ('Raw Materials', 'Food-grade Pouch', 'RM-POUCH', 'PIECE', '1.20', '0.00', '500.000', 365),
    ('Raw Materials', 'PET Bottle', 'RM-PET-BOTTLE', 'PIECE', '3.50', '0.00', '250.000', 365),
    ('Fresh Milk', 'Pasteurized Full Cream Milk', 'FG-FULL-CREAM-MILK', 'LITER', '62.00', '82.00', '50.000', 2),
    ('Fresh Milk', 'Toned Milk', 'FG-TONED-MILK', 'LITER', '48.00', '66.00', '75.000', 2),
    ('Fresh Milk', 'Double Toned Milk', 'FG-DOUBLE-TONED-MILK', 'LITER', '42.00', '58.00', '75.000', 2),
    ('Fresh Milk', 'Buffalo Milk', 'FG-BUFFALO-MILK', 'LITER', '72.00', '94.00', '40.000', 2),
    ('Cultured Products', 'Curd Cup', 'FG-CURD-CUP', 'PACK', '18.00', '28.00', '60.000', 7),
    ('Cultured Products', 'Greek Yogurt', 'FG-GREEK-YOGURT', 'PACK', '82.00', '135.00', '30.000', 10),
    ('Cultured Products', 'Sweet Lassi', 'FG-LASSI', 'PACK', '26.00', '42.00', '50.000', 7),
    ('Butter & Ghee', 'Table Butter 500g', 'FG-BUTTER-500', 'PACK', '235.00', '310.00', '25.000', 90),
    ('Butter & Ghee', 'Pure Ghee 1L', 'FG-GHEE-1L', 'LITER', '560.00', '720.00', '20.000', 180),
    ('Paneer & Cheese', 'Fresh Paneer', 'FG-PANEER', 'KILOGRAM', '320.00', '430.00', '20.000', 7),
    ('Paneer & Cheese', 'Cheddar Cheese', 'FG-CHEDDAR', 'KILOGRAM', '430.00', '560.00', '15.000', 120),
    ('Cream & Desserts', 'Fresh Cream 200ml', 'FG-CREAM-200', 'PACK', '68.00', '98.00', '30.000', 7),
    ('Cream & Desserts', 'Vanilla Ice Cream 1L', 'FG-ICECREAM-1L', 'PACK', '245.00', '360.00', '20.000', 180),
    ('Powder & Ingredients', 'Skimmed Milk Powder', 'FG-SMP', 'KILOGRAM', '410.00', '535.00', '25.000', 365),
    ('Powder & Ingredients', 'Dairy Whitener', 'FG-WHITENER', 'KILOGRAM', '390.00', '505.00', '20.000', 365),
]


def create_erp_defaults(sender, **kwargs):
    from dairyapp.models import Product, ProductCategory

    categories = {}
    for name, kind, description in DEFAULT_CATEGORIES:
        category, _ = ProductCategory.objects.get_or_create(
            name=name,
            defaults={'kind': kind, 'description': description},
        )
        categories[name] = category

    for category_name, name, sku, unit, purchase_price, sale_price, reorder_level, shelf_life_days in DEFAULT_PRODUCTS:
        category = categories[category_name]
        Product.objects.get_or_create(
            sku=sku,
            defaults={
                'category': category,
                'name': name,
                'unit': unit,
                'purchase_price': Decimal(purchase_price),
                'sale_price': Decimal(sale_price),
                'reorder_level': Decimal(reorder_level),
                'shelf_life_days': shelf_life_days,
            },
        )

    # Older Kakaji installs used a singular category name. Merge those products into the new plural category.
    legacy_category = ProductCategory.objects.filter(Q(name='Raw Material') | Q(name='Finished Good')).first()
    if legacy_category:
        target_name = 'Raw Materials' if legacy_category.kind == ProductCategory.Kind.RAW_MATERIAL else 'Fresh Milk'
        legacy_category.products.update(category=categories[target_name])
        legacy_category.delete()
