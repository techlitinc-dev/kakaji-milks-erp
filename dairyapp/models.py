from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.db.models import Sum
from django.utils import timezone


CURRENCY_DECIMAL_PLACES = Decimal('0.01')
QUANTITY_DECIMAL_PLACES = Decimal('0.001')


def document_number(prefix, model, field_name):
    today = timezone.localdate()
    prefix = f'{prefix}-{today:%Y%m%d}'
    count = model.objects.filter(**{f'{field_name}__startswith': prefix}).count() + 1
    return f'{prefix}-{count:04d}'


def purchase_order_number():
    return document_number('KM-PO', PurchaseOrder, 'order_number')


def sale_invoice_number():
    return document_number('KM-SI', CustomerSale, 'invoice_number')


def production_batch_number():
    return document_number('KM-BATCH', ProductionBatch, 'batch_number')


#*******************************************#
#       ||  Vendor Models Started  ||       #
#*******************************************#

class Vendor(models.Model):
    managername = models.CharField(max_length=200)
    vendorname = models.CharField(max_length=200, db_index=True, unique=True)
    joiningdate = models.DateField(auto_now_add=True)
    address = models.CharField(max_length=200, db_index=True)
    vendorcontact = models.CharField(max_length=14, db_index=True)
    status = models.BooleanField(default=True)

    class Meta:
        ordering = ('vendorname',)

    def __str__(self):
        return self.vendorname


class MilkCategory(models.Model):
    CHOICES1 = (
        ('Cow', 'Cow'),
        ('Buffaloe', 'Buffalo'),
        ('Others', 'Others'),
    )
    animalname = models.CharField(max_length=200, choices=CHOICES1)
    milkprice = models.FloatField(max_length=200, db_index=True)
    related_vendor = models.ForeignKey(Vendor, related_name='MilkCategory', on_delete=models.CASCADE, null=True)

    def __str__(self):
        return f'{self.animalname} ---- ₹{self.milkprice} per liter'


class vendorledger(models.Model):
    related_vendor = models.ForeignKey(Vendor, related_name='vendorledger', on_delete=models.CASCADE, null=True)
    related_milkcategory = models.ForeignKey(MilkCategory, related_name='vendorledger', on_delete=models.CASCADE, null=True)
    date = models.CharField(max_length=1000000, db_index=True)
    price = models.FloatField(max_length=1000000, db_index=True, default=0.0)
    quantity = models.FloatField(max_length=1000000, db_index=True, default=0.0)
    total = models.FloatField(max_length=1000000, db_index=True, default=0.0)

    class Meta:
        ordering = ('-date',)


#****************************************************#
#       ||  Customer Models (User) Started  ||       #
#****************************************************#

class Profile(models.Model):
    CHOICES1 = (
        ('Admin', 'Admin'),
        ('Customer', 'Customer'),
        ('Manager', 'Manager'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    user_type = models.CharField(max_length=20, null=True, blank=False, choices=CHOICES1)
    contact_number = models.CharField(max_length=20, null=True, unique=True)
    joining_data = models.DateField(auto_now_add=False)
    address = models.CharField(max_length=500, null=True)

    class Meta:
        ordering = ('-user_type',)

    def __str__(self):
        return f'{self.user.first_name} {self.user.last_name}'


class CustomerMilkCategory(models.Model):
    CHOICES1 = (
        ('Cow', 'Cow'),
        ('Buffaloe', 'Buffalo'),
        ('Others', 'Others'),
    )
    animalname = models.CharField(max_length=200, choices=CHOICES1)
    milkprice = models.FloatField(max_length=200, db_index=True)
    related_customer = models.ForeignKey(User, related_name='CustomerMilkCategory', on_delete=models.CASCADE, null=True)

    def fullname(self):
        return f'{self.related_customer.first_name} {self.related_customer.last_name}'

    def __str__(self):
        return f'{self.related_customer}: ({self.animalname}, ₹{self.milkprice})'


class Customerledger(models.Model):
    related_milk_category = models.ForeignKey(CustomerMilkCategory, related_name='Customerledger', on_delete=models.CASCADE, null=True)
    related_customer = models.ForeignKey(User, related_name='Customerledger', on_delete=models.CASCADE, null=True)
    date = models.CharField(max_length=1000000, db_index=True)
    price = models.FloatField(max_length=1000000, db_index=True, default=0.0)
    quantity = models.FloatField(max_length=1000000, db_index=True, default=0.0)
    total = models.FloatField(max_length=1000000, db_index=True, default=0.0)

    class Meta:
        ordering = ('-date',)


#************************************************#
#       ||  Kakaji Milks ERP Core Models  ||     #
#************************************************#

class ProductCategory(models.Model):
    class Kind(models.TextChoices):
        RAW_MATERIAL = 'RAW_MATERIAL', 'Raw Material'
        FINISHED_GOOD = 'FINISHED_GOOD', 'Finished Good'

    name = models.CharField(max_length=120, unique=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.FINISHED_GOOD)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ('kind', 'name')

    def __str__(self):
        return self.name


class Product(models.Model):
    class Unit(models.TextChoices):
        LITER = 'LITER', 'Liter'
        MILLILITER = 'MILLILITER', 'Milliliter'
        KILOGRAM = 'KILOGRAM', 'Kilogram'
        GRAM = 'GRAM', 'Gram'
        PIECE = 'PIECE', 'Piece'
        PACK = 'PACK', 'Pack'
        CARTON = 'CARTON', 'Carton'

    category = models.ForeignKey(ProductCategory, related_name='products', on_delete=models.PROTECT)
    name = models.CharField(max_length=160, db_index=True)
    sku = models.CharField(max_length=60, unique=True)
    unit = models.CharField(max_length=20, choices=Unit.choices, default=Unit.LITER)
    purchase_price = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    sale_price = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    stock_quantity = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal('0.000'))
    reorder_level = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal('0.000'))
    shelf_life_days = models.PositiveIntegerField(default=7)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('category__kind', 'name')

    def __str__(self):
        return f'{self.name} ({self.sku})'

    @property
    def stock_value(self):
        return (self.stock_quantity * self.purchase_price).quantize(CURRENCY_DECIMAL_PLACES)

    @property
    def is_low_stock(self):
        return self.stock_quantity <= self.reorder_level

    @property
    def kind(self):
        return self.category.kind


class MilkCollection(models.Model):
    class Session(models.TextChoices):
        MORNING = 'MORNING', 'Morning'
        EVENING = 'EVENING', 'Evening'

    class MilkType(models.TextChoices):
        COW = 'COW', 'Cow Milk'
        BUFFALO = 'BUFFALO', 'Buffalo Milk'
        MIXED = 'MIXED', 'Mixed Milk'
        OTHER = 'OTHER', 'Other'

    class QualityGrade(models.TextChoices):
        PREMIUM = 'PREMIUM', 'Premium'
        GRADE_A = 'GRADE_A', 'Grade A'
        GRADE_B = 'GRADE_B', 'Grade B'
        REJECTED = 'REJECTED', 'Rejected'

    vendor = models.ForeignKey(Vendor, related_name='milk_collections', on_delete=models.PROTECT)
    collection_date = models.DateField(default=timezone.localdate, db_index=True)
    session = models.CharField(max_length=20, choices=Session.choices, default=Session.MORNING)
    milk_type = models.CharField(max_length=20, choices=MilkType.choices, default=MilkType.MIXED)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    fat_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    snf_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rate = models.DecimalField(max_digits=14, decimal_places=2)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    quality_grade = models.CharField(max_length=20, choices=QualityGrade.choices, default=QualityGrade.GRADE_A)
    inventory_product = models.ForeignKey(Product, related_name='milk_collection_receipts', on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='milk_collections_created', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-collection_date', '-id')

    def __str__(self):
        return f'{self.vendor} - {self.collection_date:%d %b %Y}'

    def save(self, *args, **kwargs):
        self.total = (self.quantity * self.rate).quantize(CURRENCY_DECIMAL_PLACES)
        super().save(*args, **kwargs)


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        RECEIVED = 'RECEIVED', 'Received'
        CANCELLED = 'CANCELLED', 'Cancelled'

    order_number = models.CharField(max_length=40, unique=True, default=purchase_order_number)
    vendor = models.ForeignKey(Vendor, related_name='purchase_orders', on_delete=models.PROTECT)
    order_date = models.DateField(default=timezone.localdate, db_index=True)
    expected_delivery = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    tax_percent = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='purchase_orders_created', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-order_date', '-id')

    def __str__(self):
        return self.order_number

    @property
    def paid_amount(self):
        paid = self.payments.aggregate(total=Sum('amount'))['total']
        return paid or Decimal('0.00')

    @property
    def balance(self):
        return self.total - self.paid_amount


class PurchaseItem(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name='purchase_items', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    received_quantity = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal('0.000'))
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    line_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        ordering = ('id',)

    def __str__(self):
        return f'{self.purchase_order} - {self.product}'

    def save(self, *args, **kwargs):
        self.line_total = (self.quantity * self.unit_price - self.discount).quantize(CURRENCY_DECIMAL_PLACES)
        super().save(*args, **kwargs)


class CustomerSale(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        PROCESSING = 'PROCESSING', 'Processing'
        DELIVERED = 'DELIVERED', 'Delivered'
        CANCELLED = 'CANCELLED', 'Cancelled'

    invoice_number = models.CharField(max_length=40, unique=True, default=sale_invoice_number)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='erp_sales', on_delete=models.PROTECT)
    sale_date = models.DateField(default=timezone.localdate, db_index=True)
    delivery_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED, db_index=True)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    tax_percent = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    delivery_address = models.CharField(max_length=300, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='sales_created', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-sale_date', '-id')

    def __str__(self):
        return self.invoice_number

    @property
    def paid_amount(self):
        paid = self.payments.aggregate(total=Sum('amount'))['total']
        return paid or Decimal('0.00')

    @property
    def balance(self):
        return self.total - self.paid_amount

    @property
    def payment_status(self):
        if self.total == 0:
            return 'UNPAID'
        if self.paid_amount >= self.total:
            return 'PAID'
        if self.paid_amount > 0:
            return 'PARTIAL'
        return 'UNPAID'


class SaleItem(models.Model):
    sale = models.ForeignKey(CustomerSale, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name='sale_items', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    line_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        ordering = ('id',)

    def __str__(self):
        return f'{self.sale} - {self.product}'

    def save(self, *args, **kwargs):
        self.line_total = (self.quantity * self.unit_price - self.discount).quantize(CURRENCY_DECIMAL_PLACES)
        super().save(*args, **kwargs)


class ProductionBatch(models.Model):
    class Status(models.TextChoices):
        PLANNED = 'PLANNED', 'Planned'
        IN_PRODUCTION = 'IN_PRODUCTION', 'In Production'
        COMPLETED = 'COMPLETED', 'Completed'
        QUALITY_HOLD = 'QUALITY_HOLD', 'Quality Hold'
        CANCELLED = 'CANCELLED', 'Cancelled'

    batch_number = models.CharField(max_length=40, unique=True, default=production_batch_number)
    product = models.ForeignKey(Product, related_name='production_batches', on_delete=models.PROTECT)
    planned_quantity = models.DecimalField(max_digits=14, decimal_places=3)
    actual_quantity = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal('0.000'))
    production_date = models.DateField(default=timezone.localdate, db_index=True)
    expiry_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED, db_index=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='production_batches_created', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-production_date', '-id')

    def __str__(self):
        return f'{self.batch_number} - {self.product}'

    @property
    def material_cost(self):
        cost = self.ingredients.aggregate(total=Sum('line_total'))['total']
        return cost or Decimal('0.00')

    @property
    def cost_per_unit(self):
        if self.actual_quantity == 0:
            return Decimal('0.00')
        return (self.material_cost / self.actual_quantity).quantize(CURRENCY_DECIMAL_PLACES)


class BatchIngredient(models.Model):
    batch = models.ForeignKey(ProductionBatch, related_name='ingredients', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name='batch_ingredients', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    line_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        ordering = ('id',)

    def __str__(self):
        return f'{self.batch} - {self.product}'

    def save(self, *args, **kwargs):
        if self.unit_cost == 0 and self.product_id:
            self.unit_cost = self.product.purchase_price
        self.line_total = (self.quantity * self.unit_cost).quantize(CURRENCY_DECIMAL_PLACES)
        super().save(*args, **kwargs)


class StockMovement(models.Model):
    class MovementType(models.TextChoices):
        PURCHASE = 'PURCHASE', 'Purchase Receipt'
        CONSUMPTION = 'CONSUMPTION', 'Production Consumption'
        PRODUCTION_IN = 'PRODUCTION_IN', 'Production Output'
        SALE = 'SALE', 'Sale Dispatch'
        WASTAGE = 'WASTAGE', 'Wastage'
        ADJUSTMENT = 'ADJUSTMENT', 'Stock Adjustment'
        REVERSAL = 'REVERSAL', 'Cancellation Reversal'

    movement_date = models.DateField(default=timezone.localdate, db_index=True)
    product = models.ForeignKey(Product, related_name='stock_movements', on_delete=models.PROTECT)
    movement_type = models.CharField(max_length=20, choices=MovementType.choices, db_index=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    reference = models.CharField(max_length=80, blank=True)
    batch = models.ForeignKey(ProductionBatch, related_name='stock_movements', on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.CharField(max_length=300, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='stock_movements_created', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-movement_date', '-id')

    def __str__(self):
        return f'{self.get_movement_type_display()} - {self.product}'

    @property
    def total_value(self):
        return (self.quantity * self.unit_cost).quantize(CURRENCY_DECIMAL_PLACES)


class QualityCheck(models.Model):
    class Result(models.TextChoices):
        PASS = 'PASS', 'Pass'
        ON_HOLD = 'ON_HOLD', 'On Hold'
        REJECT = 'REJECT', 'Reject'

    batch = models.ForeignKey(ProductionBatch, related_name='quality_checks', on_delete=models.CASCADE, null=True, blank=True)
    product = models.ForeignKey(Product, related_name='quality_checks', on_delete=models.SET_NULL, null=True, blank=True)
    check_date = models.DateField(default=timezone.localdate, db_index=True)
    fat_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    snf_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    temperature_celsius = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    ph_level = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    microbial_count = models.PositiveIntegerField(null=True, blank=True)
    visual_inspection = models.CharField(max_length=200, blank=True)
    result = models.CharField(max_length=20, choices=Result.choices, default=Result.PASS, db_index=True)
    notes = models.TextField(blank=True)
    checked_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='quality_checks_created', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-check_date', '-id')

    def __str__(self):
        target = self.batch or self.product
        return f'{target} - {self.get_result_display()}'


class Expense(models.Model):
    class Category(models.TextChoices):
        PROCUREMENT = 'PROCUREMENT', 'Procurement'
        PRODUCTION = 'PRODUCTION', 'Production'
        SALES = 'SALES', 'Sales & Distribution'
        ADMIN = 'ADMIN', 'Administration'
        MAINTENANCE = 'MAINTENANCE', 'Maintenance'
        TRANSPORT = 'TRANSPORT', 'Transport'
        OTHER = 'OTHER', 'Other'

    expense_date = models.DateField(default=timezone.localdate, db_index=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=[
        ('CASH', 'Cash'),
        ('BANK', 'Bank Transfer'),
        ('UPI', 'UPI'),
        ('CARD', 'Card'),
        ('CREDIT', 'Credit'),
    ], default='CASH')
    reference = models.CharField(max_length=80, blank=True)
    description = models.CharField(max_length=300)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='expenses_created', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-expense_date', '-id')

    def __str__(self):
        return f'{self.get_category_display()} - {self.amount}'


class Payment(models.Model):
    class PartyType(models.TextChoices):
        VENDOR = 'VENDOR', 'Vendor'
        CUSTOMER = 'CUSTOMER', 'Customer'

    class Direction(models.TextChoices):
        PAID = 'PAID', 'Paid'
        RECEIVED = 'RECEIVED', 'Received'

    class Method(models.TextChoices):
        CASH = 'CASH', 'Cash'
        BANK = 'BANK', 'Bank Transfer'
        UPI = 'UPI', 'UPI'
        CARD = 'CARD', 'Card'

    party_type = models.CharField(max_length=20, choices=PartyType.choices, db_index=True)
    direction = models.CharField(max_length=20, choices=Direction.choices, db_index=True)
    vendor = models.ForeignKey(Vendor, related_name='payments', on_delete=models.SET_NULL, null=True, blank=True)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='customer_payments', on_delete=models.SET_NULL, null=True, blank=True)
    purchase_order = models.ForeignKey(PurchaseOrder, related_name='payments', on_delete=models.SET_NULL, null=True, blank=True)
    sale_order = models.ForeignKey(CustomerSale, related_name='payments', on_delete=models.SET_NULL, null=True, blank=True)
    payment_date = models.DateField(default=timezone.localdate, db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.CASH)
    reference = models.CharField(max_length=80, blank=True)
    notes = models.CharField(max_length=300, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='payments_created', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-payment_date', '-id')

    def __str__(self):
        party = self.vendor or self.customer
        return f'{self.get_direction_display()} - {party} - {self.amount}'
