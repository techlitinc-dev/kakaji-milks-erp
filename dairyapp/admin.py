from django.contrib import admin

from dairyapp.models import (
    BatchIngredient,
    CustomerMilkCategory,
    CustomerSale,
    Customerledger,
    Expense,
    MilkCategory,
    MilkCollection,
    Payment,
    Product,
    ProductCategory,
    ProductionBatch,
    Profile,
    PurchaseItem,
    PurchaseOrder,
    QualityCheck,
    SaleItem,
    StockMovement,
    Vendor,
    vendorledger,
)


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 1


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 1


class BatchIngredientInline(admin.TabularInline):
    model = BatchIngredient
    extra = 1


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ('vendorname', 'managername', 'joiningdate', 'vendorcontact', 'status')
    search_fields = ('vendorname', 'vendorcontact', 'address')
    list_filter = ('status',)


@admin.register(MilkCategory)
class MilkCategoryAdmin(admin.ModelAdmin):
    list_display = ('animalname', 'milkprice', 'related_vendor')
    list_filter = ('animalname', 'milkprice')


@admin.register(vendorledger)
class VendorLedgerAdmin(admin.ModelAdmin):
    list_display = ('related_vendor', 'related_milkcategory', 'date', 'price', 'quantity', 'total')


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'user_type', 'contact_number', 'address')
    list_filter = ('user_type',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'contact_number')


@admin.register(CustomerMilkCategory)
class CustomerMilkCategoryAdmin(admin.ModelAdmin):
    list_display = ('fullname', 'animalname', 'milkprice')
    list_filter = ('animalname', 'milkprice')


@admin.register(Customerledger)
class CustomerLedgerAdmin(admin.ModelAdmin):
    list_display = ('related_customer', 'date', 'quantity', 'price', 'total')


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'kind')
    list_filter = ('kind',)
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'category', 'unit', 'stock_quantity', 'reorder_level', 'sale_price', 'is_active')
    list_filter = ('category', 'unit', 'is_active')
    search_fields = ('name', 'sku')


@admin.register(MilkCollection)
class MilkCollectionAdmin(admin.ModelAdmin):
    list_display = ('vendor', 'collection_date', 'session', 'milk_type', 'quantity', 'rate', 'total', 'quality_grade')
    list_filter = ('collection_date', 'session', 'milk_type', 'quality_grade')
    search_fields = ('vendor__vendorname',)


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'vendor', 'order_date', 'status', 'total')
    list_filter = ('status', 'order_date')
    search_fields = ('order_number', 'vendor__vendorname')
    inlines = (PurchaseItemInline,)


@admin.register(CustomerSale)
class CustomerSaleAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'customer', 'sale_date', 'status', 'total')
    list_filter = ('status', 'sale_date')
    search_fields = ('invoice_number', 'customer__username', 'customer__first_name', 'customer__last_name')
    inlines = (SaleItemInline,)


@admin.register(ProductionBatch)
class ProductionBatchAdmin(admin.ModelAdmin):
    list_display = ('batch_number', 'product', 'planned_quantity', 'actual_quantity', 'production_date', 'status')
    list_filter = ('status', 'production_date')
    search_fields = ('batch_number', 'product__name')
    inlines = (BatchIngredientInline,)


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('movement_date', 'product', 'movement_type', 'quantity', 'unit_cost', 'reference')
    list_filter = ('movement_type', 'movement_date')
    search_fields = ('product__name', 'reference')


@admin.register(QualityCheck)
class QualityCheckAdmin(admin.ModelAdmin):
    list_display = ('check_date', 'batch', 'product', 'fat_percent', 'snf_percent', 'temperature_celsius', 'result')
    list_filter = ('result', 'check_date')


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('expense_date', 'category', 'amount', 'payment_method', 'description')
    list_filter = ('category', 'payment_method', 'expense_date')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_date', 'party_type', 'direction', 'vendor', 'customer', 'amount', 'method')
    list_filter = ('party_type', 'direction', 'method', 'payment_date')
    search_fields = ('vendor__vendorname', 'customer__username', 'reference')
