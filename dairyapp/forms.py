import datetime
from decimal import Decimal

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory

from dairyapp import models
from dairyapp.models import (
    BatchIngredient,
    CustomerSale,
    CustomerSale as SaleModel,
    Expense,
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
)


class BootstrapFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = 'form-check-input' if isinstance(field.widget, forms.CheckboxInput) else 'form-control'
            field.widget.attrs['class'] = f'{field.widget.attrs.get("class", "")} {css_class}'.strip()


class DateInput(forms.DateInput):
    input_type = 'date'


class contactForm(forms.Form):
    name = forms.CharField(required=True, max_length=100)
    subject = forms.CharField(required=True, max_length=100)
    email = forms.EmailField(required=True)
    message = forms.CharField(required=True, widget=forms.Textarea(attrs={'cols': 20, 'rows': 3}))


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=False)
    last_name = forms.CharField(max_length=30, required=False)
    email = forms.EmailField(max_length=254, help_text='Required. Inform a valid email address.')

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')


class AddVendorForm(forms.Form):
    CHOICES = (
        ('Cow', 'Cow'),
        ('Buffaloe', 'Buffaloe'),
        ('Others', 'Others'),
    )
    Manager_Name = forms.CharField(required=True, max_length=200)
    Vendor_Name = forms.CharField(required=True, max_length=200)
    joining_date = forms.DateField(initial=datetime.date.today)
    Address = forms.CharField(required=True)
    Vendor_Contact = forms.CharField(required=True)
    Status = forms.BooleanField(required=False, initial=True)


class MilkCategoryForm(forms.ModelForm):
    class Meta:
        model = models.MilkCategory
        fields = ('animalname', 'milkprice', 'related_vendor')


class vendorledgerForm(forms.Form):
    CHOICES1 = (
        ('Cow', 'Cow'),
        ('Buffaloe', 'Buffaloe'),
        ('Others', 'Others'),
    )
    CHOICES2 = (
        ('Sunday', 'Sunday'),
        ('Monday', 'Monday'),
        ('Tuesday', 'Tuesday'),
        ('Wednesday', 'Wednesday'),
        ('Thursday', 'Thursday'),
        ('Friday', 'Friday'),
        ('Saturday', 'Saturday'),
    )
    Milk_Category = forms.ChoiceField(label='', choices=CHOICES1)
    Day = forms.ChoiceField(label='', choices=CHOICES2)
    Quantity = forms.CharField(label='', required=False)


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ('user', 'user_type', 'contact_number', 'joining_data', 'address')
        widgets = {'joining_data': DateInput()}


class CustomerMilkCategoryForm(forms.ModelForm):
    class Meta:
        model = models.CustomerMilkCategory
        fields = ('animalname', 'milkprice', 'related_customer')


#************************************************#
#       ||  Kakaji Milks ERP Forms  ||          #
#************************************************#

class VendorForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Vendor
        fields = ('vendorname', 'vendorcontact', 'address', 'status')
        labels = {
            'vendorname': 'Vendor / Farmer Name',
            'vendorcontact': 'Contact Number',
        }


class CustomerCreationForm(BootstrapFormMixin, forms.Form):
    username = forms.CharField(max_length=150)
    first_name = forms.CharField(max_length=30, required=False)
    last_name = forms.CharField(max_length=30, required=False)
    email = forms.EmailField(required=False)
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Confirm Password', widget=forms.PasswordInput)
    contact_number = forms.CharField(max_length=20)
    joining_data = forms.DateField(initial=datetime.date.today, widget=DateInput())
    address = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}))

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('A user with this username already exists.')
        return username

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('password1') != cleaned_data.get('password2'):
            self.add_error('password2', 'Passwords do not match.')
        return cleaned_data

    def save(self):
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            first_name=self.cleaned_data.get('first_name', ''),
            last_name=self.cleaned_data.get('last_name', ''),
            email=self.cleaned_data.get('email', ''),
            password=self.cleaned_data['password1'],
        )
        Profile.objects.create(
            user=user,
            user_type='Customer',
            contact_number=self.cleaned_data['contact_number'],
            joining_data=self.cleaned_data['joining_data'],
            address=self.cleaned_data['address'],
        )
        return user


class ProductCategoryForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProductCategory
        fields = ('name', 'kind', 'description')


class ProductForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ('category', 'name', 'sku', 'unit', 'purchase_price', 'sale_price', 'reorder_level', 'shelf_life_days', 'is_active')
        widgets = {
            'purchase_price': forms.NumberInput(attrs={'min': '0', 'step': '0.01'}),
            'sale_price': forms.NumberInput(attrs={'min': '0', 'step': '0.01'}),
            'reorder_level': forms.NumberInput(attrs={'min': '0', 'step': '0.001'}),
            'shelf_life_days': forms.NumberInput(attrs={'min': '0'}),
        }


class StockAdjustmentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = StockMovement
        fields = ('product', 'movement_type', 'quantity', 'unit_cost', 'notes')
        widgets = {
            'quantity': forms.NumberInput(attrs={'min': '0.001', 'step': '0.001'}),
            'unit_cost': forms.NumberInput(attrs={'min': '0', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['movement_type'].choices = [
            (StockMovement.MovementType.ADJUSTMENT, 'Add Stock'),
            (StockMovement.MovementType.WASTAGE, 'Remove Wastage'),
        ]

    def clean_quantity(self):
        quantity = self.cleaned_data['quantity']
        if quantity <= 0:
            raise ValidationError('Quantity must be greater than zero.')
        return quantity


class MilkCollectionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = MilkCollection
        fields = ('vendor', 'collection_date', 'session', 'milk_type', 'quantity', 'fat_percent', 'snf_percent', 'rate', 'quality_grade', 'inventory_product', 'notes')
        widgets = {
            'collection_date': DateInput(),
            'quantity': forms.NumberInput(attrs={'min': '0.001', 'step': '0.001'}),
            'rate': forms.NumberInput(attrs={'min': '0', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['inventory_product'].queryset = Product.objects.filter(category__kind=ProductCategory.Kind.RAW_MATERIAL, is_active=True).order_by('name')
        self.fields['inventory_product'].required = False

    def clean_quantity(self):
        quantity = self.cleaned_data['quantity']
        if quantity <= 0:
            raise ValidationError('Milk quantity must be greater than zero.')
        return quantity


class PurchaseOrderForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ('vendor', 'order_date', 'expected_delivery', 'status', 'discount', 'tax_percent', 'notes')
        widgets = {
            'order_date': DateInput(),
            'expected_delivery': DateInput(),
            'discount': forms.NumberInput(attrs={'min': '0', 'step': '0.01'}),
            'tax_percent': forms.NumberInput(attrs={'min': '0', 'step': '0.01'}),
        }


class PurchaseItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = PurchaseItem
        fields = ('product', 'quantity', 'unit_price', 'discount')
        widgets = {
            'quantity': forms.NumberInput(attrs={'min': '0.001', 'step': '0.001', 'class': 'item-quantity'}),
            'unit_price': forms.NumberInput(attrs={'min': '0', 'step': '0.01', 'class': 'item-price'}),
            'discount': forms.NumberInput(attrs={'min': '0', 'step': '0.01', 'class': 'item-discount'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(is_active=True).order_by('category__kind', 'name')


class SaleOrderForm(BootstrapFormMixin, forms.ModelForm):
    initial_payment = forms.DecimalField(max_digits=14, decimal_places=2, required=False, min_value=Decimal('0.00'), initial=Decimal('0.00'))

    class Meta:
        model = CustomerSale
        fields = ('customer', 'sale_date', 'delivery_date', 'status', 'discount', 'tax_percent', 'delivery_address', 'notes')
        widgets = {
            'sale_date': DateInput(),
            'delivery_date': DateInput(),
            'discount': forms.NumberInput(attrs={'min': '0', 'step': '0.01', 'class': 'order-discount'}),
            'tax_percent': forms.NumberInput(attrs={'min': '0', 'step': '0.01', 'class': 'order-tax'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer'].queryset = User.objects.filter(profile__user_type='Customer').order_by('first_name', 'last_name', 'username')


class SaleItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = SaleItem
        fields = ('product', 'quantity', 'unit_price', 'discount')
        widgets = {
            'quantity': forms.NumberInput(attrs={'min': '0.001', 'step': '0.001', 'class': 'item-quantity'}),
            'unit_price': forms.NumberInput(attrs={'min': '0', 'step': '0.01', 'class': 'item-price'}),
            'discount': forms.NumberInput(attrs={'min': '0', 'step': '0.01', 'class': 'item-discount'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(category__kind=ProductCategory.Kind.FINISHED_GOOD, is_active=True).order_by('name')


class ProductionBatchForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProductionBatch
        fields = ('product', 'planned_quantity', 'production_date', 'status', 'notes')
        widgets = {
            'production_date': DateInput(),
            'planned_quantity': forms.NumberInput(attrs={'min': '0.001', 'step': '0.001'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(category__kind=ProductCategory.Kind.FINISHED_GOOD, is_active=True).order_by('name')


class BatchIngredientForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = BatchIngredient
        fields = ('product', 'quantity', 'unit_cost')
        widgets = {
            'quantity': forms.NumberInput(attrs={'min': '0.001', 'step': '0.001', 'class': 'item-quantity'}),
            'unit_cost': forms.NumberInput(attrs={'min': '0', 'step': '0.01', 'class': 'item-price'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(category__kind=ProductCategory.Kind.RAW_MATERIAL, is_active=True).order_by('name')


class QualityCheckForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = QualityCheck
        fields = ('batch', 'product', 'check_date', 'fat_percent', 'snf_percent', 'temperature_celsius', 'ph_level', 'microbial_count', 'visual_inspection', 'result', 'notes')
        widgets = {
            'check_date': DateInput(),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['batch'].queryset = ProductionBatch.objects.select_related('product').order_by('-production_date')
        self.fields['product'].queryset = Product.objects.filter(is_active=True).order_by('name')
        self.fields['batch'].required = False
        self.fields['product'].required = False

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get('batch') and not cleaned_data.get('product'):
            raise ValidationError('Choose a production batch or a product for this quality check.')
        return cleaned_data


class ExpenseForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Expense
        fields = ('expense_date', 'category', 'amount', 'payment_method', 'reference', 'description')
        widgets = {
            'expense_date': DateInput(),
            'amount': forms.NumberInput(attrs={'min': '0.01', 'step': '0.01'}),
        }


class PaymentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Payment
        fields = ('vendor', 'customer', 'purchase_order', 'sale_order', 'payment_date', 'amount', 'method', 'reference', 'notes')
        widgets = {
            'payment_date': DateInput(),
            'amount': forms.NumberInput(attrs={'min': '0.01', 'step': '0.01'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['vendor'].queryset = Vendor.objects.filter(status=True).order_by('vendorname')
        self.fields['customer'].queryset = User.objects.filter(profile__user_type='Customer').order_by('first_name', 'last_name', 'username')
        self.fields['purchase_order'].queryset = PurchaseOrder.objects.select_related('vendor').order_by('-order_date')
        self.fields['sale_order'].queryset = CustomerSale.objects.select_related('customer').order_by('-sale_date')
        for field_name in ('vendor', 'customer', 'purchase_order', 'sale_order'):
            self.fields[field_name].required = False

    def clean(self):
        cleaned_data = super().clean()
        vendor_side = bool(cleaned_data.get('vendor') or cleaned_data.get('purchase_order'))
        customer_side = bool(cleaned_data.get('customer') or cleaned_data.get('sale_order'))
        if vendor_side == customer_side:
            raise ValidationError('Select exactly one vendor/purchase or customer/sale record.')
        if cleaned_data.get('purchase_order') and cleaned_data.get('vendor') and cleaned_data['purchase_order'].vendor != cleaned_data['vendor']:
            self.add_error('vendor', 'This purchase order belongs to a different vendor.')
        if cleaned_data.get('sale_order') and cleaned_data.get('customer') and cleaned_data['sale_order'].customer != cleaned_data['customer']:
            self.add_error('customer', 'This sale invoice belongs to a different customer.')
        return cleaned_data


class ReportFilterForm(BootstrapFormMixin, forms.Form):
    REPORT_TYPES = (
        ('business', 'Business Summary'),
        ('sales', 'Sales Report'),
        ('purchases', 'Purchase Report'),
        ('production', 'Production Report'),
        ('inventory', 'Inventory Report'),
        ('milk', 'Milk Collection Report'),
        ('finance', 'Finance Report'),
    )
    report_type = forms.ChoiceField(choices=REPORT_TYPES, required=False)
    start_date = forms.DateField(required=False, widget=DateInput())
    end_date = forms.DateField(required=False, widget=DateInput())

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('start_date') and cleaned_data.get('end_date') and cleaned_data['start_date'] > cleaned_data['end_date']:
            raise ValidationError('Start date cannot be later than end date.')
        return cleaned_data


PurchaseItemFormSet = inlineformset_factory(
    PurchaseOrder,
    PurchaseItem,
    form=PurchaseItemForm,
    extra=3,
    can_delete=True,
    min_num=1,
    validate_min=True,
)

SaleItemFormSet = inlineformset_factory(
    CustomerSale,
    SaleItem,
    form=SaleItemForm,
    extra=3,
    can_delete=True,
    min_num=1,
    validate_min=True,
)

BatchIngredientFormSet = inlineformset_factory(
    ProductionBatch,
    BatchIngredient,
    form=BatchIngredientForm,
    extra=3,
    can_delete=True,
    min_num=1,
    validate_min=True,
)
