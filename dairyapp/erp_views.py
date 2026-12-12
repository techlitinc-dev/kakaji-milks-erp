import csv
from datetime import date, timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import F, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from dairyapp.forms import (
    BatchIngredientFormSet,
    CustomerCreationForm,
    ExpenseForm,
    MilkCollectionForm,
    PaymentForm,
    ProductCategoryForm,
    ProductForm,
    ProductionBatchForm,
    PurchaseItemFormSet,
    PurchaseOrderForm,
    QualityCheckForm,
    ReportFilterForm,
    SaleItemFormSet,
    SaleOrderForm,
    StockAdjustmentForm,
    VendorForm,
    contactForm,
)
from dairyapp.models import (
    CustomerSale,
    Customerledger,
    Expense,
    MilkCollection,
    Payment,
    Product,
    ProductCategory,
    ProductionBatch,
    Profile,
    PurchaseOrder,
    QualityCheck,
    StockMovement,
    Vendor,
)
from dairyapp.permissions import has_erp_access, staff_required


ZERO_MONEY = Decimal('0.00')
ZERO_QUANTITY = Decimal('0.000')


def money(value):
    return f'₹ {value:,.2f}'


def quantity(value):
    return f'{value:,.3f}'.rstrip('0').rstrip('.')


def sum_field(queryset, field):
    return queryset.aggregate(total=Sum(field, default=ZERO_MONEY))['total']


def sum_quantity(queryset, field):
    return queryset.aggregate(total=Sum(field, default=ZERO_QUANTITY))['total']


def line_total(cleaned_data):
    return (cleaned_data.get('quantity', ZERO_QUANTITY) * cleaned_data.get('unit_price', ZERO_MONEY) - cleaned_data.get('discount', ZERO_MONEY)).quantize(ZERO_MONEY)


def calculate_order_totals(order, subtotal):
    order.subtotal = max(subtotal, ZERO_MONEY)
    order.discount = max(order.discount, ZERO_MONEY)
    order.tax_percent = max(order.tax_percent, ZERO_MONEY)
    taxable = max(order.subtotal - order.discount, ZERO_MONEY)
    order.tax_amount = (taxable * order.tax_percent / Decimal('100.00')).quantize(ZERO_MONEY)
    order.total = taxable + order.tax_amount


def create_stock_movement(product, movement_type, movement_quantity, unit_cost, reference, user, batch=None, notes=''):
    StockMovement.objects.create(
        product=product,
        movement_type=movement_type,
        quantity=movement_quantity,
        unit_cost=unit_cost,
        reference=reference,
        batch=batch,
        notes=notes,
        created_by=user,
    )


def home(request):
    if request.user.is_authenticated:
        if has_erp_access(request.user):
            return dashboard(request)
        profile = Profile.objects.filter(user=request.user).first()
        if profile and profile.user_type == 'Customer':
            return customer_dashboard(request)

    form = contactForm(request.POST or None)
    confirm_message = None
    if request.method == 'POST' and form.is_valid():
        confirm_message = 'Thanks for contacting Kakaji Milks. Our team will reach out shortly.'
        form = contactForm()

    return render(request, 'home.html', {'form': form, 'confirm_message': confirm_message})


@staff_required
def dashboard(request):
    today = timezone.localdate()
    month_start = today.replace(day=1)

    sales_total = sum_field(CustomerSale.objects.exclude(status=CustomerSale.Status.CANCELLED), 'total')
    purchase_total = sum_field(PurchaseOrder.objects.exclude(status=PurchaseOrder.Status.CANCELLED), 'total')
    milk_spend = sum_field(MilkCollection.objects.all(), 'total')
    expenses_total = sum_field(Expense.objects.all(), 'amount')
    inventory_value = sum(
        (product.stock_quantity * product.purchase_price for product in Product.objects.filter(is_active=True)),
        ZERO_MONEY,
    )
    customer_received = sum_field(Payment.objects.filter(party_type=Payment.PartyType.CUSTOMER, direction=Payment.Direction.RECEIVED), 'amount')
    vendor_paid = sum_field(Payment.objects.filter(party_type=Payment.PartyType.VENDOR, direction=Payment.Direction.PAID), 'amount')
    production_cost = production_material_cost(ProductionBatch.objects.filter(status=ProductionBatch.Status.COMPLETED))

    month_labels = []
    monthly_sales = []
    monthly_collections = []
    monthly_expenses = []
    year = today.year
    month = today.month
    months = []
    for _ in range(12):
        months.insert(0, (year, month))
        month -= 1
        if month == 0:
            month = 12
            year -= 1

    for year, month in months:
        month_labels.append(date(year, month, 1).strftime('%b %y'))
        monthly_sales.append(float(sum_field(CustomerSale.objects.filter(sale_date__year=year, sale_date__month=month).exclude(status=CustomerSale.Status.CANCELLED), 'total')))
        monthly_collections.append(float(sum_quantity(MilkCollection.objects.filter(collection_date__year=year, collection_date__month=month), 'quantity')))
        monthly_expenses.append(float(sum_field(Expense.objects.filter(expense_date__year=year, expense_date__month=month), 'amount')))

    top_products = Product.objects.filter(
        sale_items__sale__status__in=[CustomerSale.Status.CONFIRMED, CustomerSale.Status.PROCESSING, CustomerSale.Status.DELIVERED]
    ).annotate(
        sold_quantity=Sum('sale_items__quantity', default=ZERO_QUANTITY),
        sold_value=Sum('sale_items__line_total', default=ZERO_MONEY),
    ).order_by('-sold_value')[:6]

    context = {
        'today': today,
        'month_start': month_start,
        'kpi_cards': [
            {'label': 'Revenue', 'value': money(sales_total), 'icon': 'fa-indian-rupee-sign', 'url': 'sale_list', 'tone': 'success'},
            {'label': 'Milk Procured', 'value': f'{quantity(sum_quantity(MilkCollection.objects.all(), "quantity"))} L', 'icon': 'fa-jug-detergent', 'url': 'milk_collection_list', 'tone': 'info'},
            {'label': 'Production Cost', 'value': money(production_cost), 'icon': 'fa-industry', 'url': 'production_list', 'tone': 'warning'},
            {'label': 'Inventory Value', 'value': money(inventory_value), 'icon': 'fa-boxes-stacked', 'url': 'product_list', 'tone': 'primary'},
            {'label': 'Receivables', 'value': money(sales_total - customer_received), 'icon': 'fa-file-invoice', 'url': 'reports', 'tone': 'danger'},
            {'label': 'Payables', 'value': money(purchase_total + milk_spend - vendor_paid), 'icon': 'fa-hand-holding-dollar', 'url': 'payments', 'tone': 'purple'},
        ],
        'performance_chart': {
            'labels': month_labels,
            'sales': monthly_sales,
            'collections': monthly_collections,
            'expenses': monthly_expenses,
        },
        'low_stock_products': Product.objects.filter(is_active=True, stock_quantity__lte=F('reorder_level')).order_by('stock_quantity')[:8],
        'recent_sales': CustomerSale.objects.select_related('customer').order_by('-sale_date', '-id')[:8],
        'recent_batches': ProductionBatch.objects.select_related('product').order_by('-production_date', '-id')[:6],
        'quality_checks': QualityCheck.objects.select_related('batch', 'product').order_by('-check_date', '-id')[:6],
        'top_products': top_products,
        'counts': {
            'customers': Profile.objects.filter(user_type='Customer').count(),
            'vendors': Vendor.objects.filter(status=True).count(),
            'products': Product.objects.filter(is_active=True).count(),
            'pending_purchases': PurchaseOrder.objects.filter(status=PurchaseOrder.Status.PENDING).count(),
        },
    }
    return render(request, 'erp/dashboard.html', context)


def production_material_cost(batch_queryset):
    return sum((sum_field(batch.ingredients.all(), 'line_total') for batch in batch_queryset), ZERO_MONEY)


@login_required
def customer_dashboard(request):
    profile = Profile.objects.filter(user=request.user).first()
    if has_erp_access(request.user):
        return dashboard(request)
    if not profile or profile.user_type != 'Customer':
        return redirect('home')

    milk_entries = Customerledger.objects.filter(related_customer=request.user)
    milk_total = sum((Decimal(str(entry.total)) for entry in milk_entries), ZERO_MONEY)
    sales = CustomerSale.objects.filter(customer=request.user).exclude(status=CustomerSale.Status.CANCELLED).order_by('-sale_date', '-id')
    payments = Payment.objects.filter(customer=request.user, direction=Payment.Direction.RECEIVED).order_by('-payment_date', '-id')
    sales_total = sum_field(sales, 'total')
    paid_total = sum_field(payments, 'amount')

    context = {
        'profile': profile,
        'milk_entries': milk_entries[:12],
        'milk_total': milk_total,
        'sales': sales[:12],
        'payments': payments[:12],
        'sales_total': sales_total,
        'paid_total': paid_total,
        'balance': sales_total - paid_total,
    }
    return render(request, 'erp/customer_dashboard.html', context)


@staff_required
def product_list(request):
    products = Product.objects.select_related('category').order_by('category__kind', 'name')
    kind = request.GET.get('kind', '')
    query = request.GET.get('q', '').strip()
    if kind in dict(ProductCategory.Kind.choices):
        products = products.filter(category__kind=kind)
    if query:
        products = products.filter(models_q(query))
    inventory_value = sum((product.stock_quantity * product.purchase_price for product in products), ZERO_MONEY)
    return render(request, 'erp/product_list.html', {
        'products': products,
        'kind': kind,
        'query': query,
        'inventory_value': inventory_value,
        'categories': ProductCategory.objects.all(),
    })


def models_q(query):
    from django.db.models import Q
    return Q(name__icontains=query) | Q(sku__icontains=query) | Q(category__name__icontains=query)


@staff_required
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Product created successfully.')
        return redirect('product_list')
    return render(request, 'erp/product_form.html', {'form': form, 'title': 'Add Product'})


@staff_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Product updated successfully.')
        return redirect('product_list')
    return render(request, 'erp/product_form.html', {'form': form, 'title': 'Edit Product', 'product': product})


@staff_required
def stock_adjustment(request):
    form = StockAdjustmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        movement = form.save(commit=False)
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=movement.product.pk)
            if movement.movement_type == StockMovement.MovementType.WASTAGE:
                if product.stock_quantity < movement.quantity:
                    form.add_error('quantity', f'Only {quantity(product.stock_quantity)} {product.get_unit_display()} available.')
                else:
                    product.stock_quantity -= movement.quantity
            else:
                product.stock_quantity += movement.quantity
            if not form.errors:
                product.save(update_fields=['stock_quantity'])
                movement.product = product
                movement.reference = f'MANUAL-{timezone.localdate():%Y%m%d}'
                movement.created_by = request.user
                movement.save()
        if not form.errors:
            messages.success(request, 'Stock movement saved.')
            return redirect('product_list')
    return render(request, 'erp/stock_adjustment.html', {'form': form})


@staff_required
def category_create(request):
    form = ProductCategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Product category created.')
        return redirect('product_list')
    return render(request, 'erp/simple_form.html', {'form': form, 'title': 'Add Product Category', 'submit_label': 'Save Category'})


@staff_required
def vendor_list(request):
    vendors = Vendor.objects.all()
    query = request.GET.get('q', '').strip()
    if query:
        vendors = vendors.filter(vendorname__icontains=query)
    vendor_data = []
    for vendor in vendors:
        purchases = PurchaseOrder.objects.filter(vendor=vendor).exclude(status=PurchaseOrder.Status.CANCELLED)
        collections = MilkCollection.objects.filter(vendor=vendor)
        paid = sum_field(Payment.objects.filter(vendor=vendor, direction=Payment.Direction.PAID), 'amount')
        total_due = sum_field(purchases, 'total') + sum_field(collections, 'total')
        vendor_data.append({
            'vendor': vendor,
            'purchases': sum_field(purchases, 'total'),
            'collections': sum_field(collections, 'total'),
            'paid': paid,
            'balance': total_due - paid,
        })
    return render(request, 'erp/vendor_list.html', {'vendor_data': vendor_data, 'query': query})


@staff_required
def vendor_create(request):
    form = VendorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        vendor = form.save(commit=False)
        vendor.managername = request.user.get_full_name() or request.user.username
        vendor.save()
        messages.success(request, 'Vendor created successfully.')
        return redirect('vendor_list')
    return render(request, 'erp/simple_form.html', {'form': form, 'title': 'Add Vendor / Farmer', 'submit_label': 'Save Vendor'})


@staff_required
def customer_list(request):
    profiles = Profile.objects.filter(user_type='Customer').select_related('user').order_by('user__first_name', 'user__last_name')
    query = request.GET.get('q', '').strip()
    if query:
        profiles = profiles.filter(user_q(query))
    customer_data = []
    for profile in profiles:
        sales_total = sum_field(CustomerSale.objects.filter(customer=profile.user).exclude(status=CustomerSale.Status.CANCELLED), 'total')
        paid = sum_field(Payment.objects.filter(customer=profile.user, direction=Payment.Direction.RECEIVED), 'amount')
        customer_data.append({'profile': profile, 'sales_total': sales_total, 'paid': paid, 'balance': sales_total - paid})
    return render(request, 'erp/customer_list.html', {'customer_data': customer_data, 'query': query})


def user_q(query):
    from django.db.models import Q
    return Q(user__username__icontains=query) | Q(user__first_name__icontains=query) | Q(user__last_name__icontains=query) | Q(contact_number__icontains=query)


@staff_required
def customer_create(request):
    form = CustomerCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        messages.success(request, f'Customer account created for {user.username}.')
        return redirect('customer_list')
    return render(request, 'erp/simple_form.html', {'form': form, 'title': 'Create Customer Account', 'submit_label': 'Create Customer'})


@staff_required
def milk_collection_list(request):
    collections = MilkCollection.objects.select_related('vendor', 'inventory_product')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    vendor_id = request.GET.get('vendor')
    if start_date:
        collections = collections.filter(collection_date__gte=start_date)
    if end_date:
        collections = collections.filter(collection_date__lte=end_date)
    if vendor_id:
        collections = collections.filter(vendor_id=vendor_id)
    return render(request, 'erp/milk_collection_list.html', {
        'collections': collections[:200],
        'vendors': Vendor.objects.filter(status=True),
        'selected_vendor': int(vendor_id) if vendor_id and vendor_id.isdigit() else '',
        'start_date': start_date,
        'end_date': end_date,
        'total_quantity': sum_quantity(collections, 'quantity'),
        'total_value': sum_field(collections, 'total'),
    })


@staff_required
def milk_collection_create(request):
    form = MilkCollectionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        collection = form.save(commit=False)
        collection.created_by = request.user
        with transaction.atomic():
            collection.save()
            if collection.inventory_product_id:
                product = Product.objects.select_for_update().get(pk=collection.inventory_product.pk)
                product.stock_quantity += collection.quantity
                product.save(update_fields=['stock_quantity'])
                create_stock_movement(
                    product,
                    StockMovement.MovementType.PURCHASE,
                    collection.quantity,
                    collection.rate,
                    f'MILK-{collection.pk}',
                    request.user,
                    notes=f'Collection from {collection.vendor}',
                )
        messages.success(request, 'Milk collection recorded.')
        return redirect('milk_collection_list')
    return render(request, 'erp/milk_collection_form.html', {'form': form})


@staff_required
def purchase_list(request):
    orders = PurchaseOrder.objects.select_related('vendor').prefetch_related('items', 'payments')
    status = request.GET.get('status', '')
    query = request.GET.get('q', '').strip()
    if status:
        orders = orders.filter(status=status)
    if query:
        orders = orders.filter(order_number__icontains=query)
    return render(request, 'erp/purchase_list.html', {'orders': orders, 'status': status, 'query': query, 'status_choices': PurchaseOrder.Status.choices})


@staff_required
def purchase_create(request):
    form = PurchaseOrderForm(request.POST or None)
    formset = PurchaseItemFormSet(request.POST or None)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        subtotal = ZERO_MONEY
        for item_form in formset.forms:
            cleaned_data = getattr(item_form, 'cleaned_data', None)
            if cleaned_data and not cleaned_data.get('DELETE'):
                subtotal += line_total(cleaned_data)
        with transaction.atomic():
            order = form.save(commit=False)
            order.created_by = request.user
            calculate_order_totals(order, subtotal)
            order.save()
            formset.instance = order
            formset.save()
            if order.status == PurchaseOrder.Status.RECEIVED:
                receive_purchase_order(order, request.user)
        messages.success(request, f'Purchase order {order.order_number} created.')
        return redirect('purchase_detail', pk=order.pk)
    return render(request, 'erp/purchase_form.html', {'form': form, 'formset': formset, 'title': 'Create Purchase Order'})


@staff_required
def purchase_detail(request, pk):
    order = get_object_or_404(PurchaseOrder.objects.select_related('vendor').prefetch_related('items__product', 'payments'), pk=pk)
    return render(request, 'erp/purchase_detail.html', {'order': order})


def receive_purchase_order(order, user):
    if order.status not in [PurchaseOrder.Status.PENDING, PurchaseOrder.Status.RECEIVED]:
        return False
    with transaction.atomic():
        order = PurchaseOrder.objects.select_for_update().get(pk=order.pk)
        for item in order.items.select_related('product'):
            pending_quantity = item.quantity - item.received_quantity
            if pending_quantity <= ZERO_QUANTITY:
                continue
            product = Product.objects.select_for_update().get(pk=item.product.pk)
            product.stock_quantity += pending_quantity
            product.save(update_fields=['stock_quantity'])
            create_stock_movement(
                product,
                StockMovement.MovementType.PURCHASE,
                pending_quantity,
                item.unit_price,
                order.order_number,
                user,
                notes=f'Received from {order.vendor}',
            )
            item.received_quantity = item.quantity
            item.save(update_fields=['received_quantity'])
        order.status = PurchaseOrder.Status.RECEIVED
        order.save(update_fields=['status'])
    return True


@staff_required
def purchase_receive(request, pk):
    if request.method != 'POST':
        return redirect('purchase_detail', pk=pk)
    order = get_object_or_404(PurchaseOrder, pk=pk)
    if receive_purchase_order(order, request.user):
        messages.success(request, f'{order.order_number} marked as received and stock updated.')
    else:
        messages.warning(request, 'This purchase order cannot be received.')
    return redirect('purchase_detail', pk=pk)


@staff_required
def purchase_cancel(request, pk):
    if request.method != 'POST':
        return redirect('purchase_detail', pk=pk)
    order = get_object_or_404(PurchaseOrder.objects.prefetch_related('items__product'), pk=pk)
    if order.status == PurchaseOrder.Status.CANCELLED:
        return redirect('purchase_detail', pk=pk)
    with transaction.atomic():
        for item in order.items.select_related('product'):
            received_quantity = item.received_quantity
            if received_quantity > ZERO_QUANTITY:
                product = Product.objects.select_for_update().get(pk=item.product.pk)
                product.stock_quantity += received_quantity
                product.save(update_fields=['stock_quantity'])
                create_stock_movement(
                    product,
                    StockMovement.MovementType.REVERSAL,
                    received_quantity,
                    item.unit_price,
                    order.order_number,
                    request.user,
                    notes='Purchase cancellation stock reversal',
                )
                item.received_quantity = ZERO_QUANTITY
                item.save(update_fields=['received_quantity'])
        order.status = PurchaseOrder.Status.CANCELLED
        order.save(update_fields=['status'])
    messages.success(request, f'{order.order_number} cancelled and received stock reversed.')
    return redirect('purchase_detail', pk=pk)


@staff_required
def sale_list(request):
    sales = CustomerSale.objects.select_related('customer').prefetch_related('items', 'payments')
    status = request.GET.get('status', '')
    query = request.GET.get('q', '').strip()
    if status:
        sales = sales.filter(status=status)
    if query:
        sales = sales.filter(models_sale_q(query))
    return render(request, 'erp/sale_list.html', {'sales': sales, 'status': status, 'query': query, 'status_choices': CustomerSale.Status.choices})


def models_sale_q(query):
    from django.db.models import Q
    return Q(invoice_number__icontains=query) | Q(customer__username__icontains=query) | Q(customer__first_name__icontains=query) | Q(customer__last_name__icontains=query)


@staff_required
def sale_create(request):
    form = SaleOrderForm(request.POST or None)
    formset = SaleItemFormSet(request.POST or None)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        items_data = []
        subtotal = ZERO_MONEY
        insufficient_stock = False
        for item_form in formset.forms:
            cleaned_data = getattr(item_form, 'cleaned_data', None)
            if not cleaned_data or cleaned_data.get('DELETE'):
                continue
            product = cleaned_data['product']
            item_quantity = cleaned_data['quantity']
            if product.stock_quantity < item_quantity:
                item_form.add_error('quantity', f'Only {quantity(product.stock_quantity)} {product.get_unit_display()} available.')
                insufficient_stock = True
            items_data.append(cleaned_data)
            subtotal += line_total(cleaned_data)
        if not insufficient_stock:
            with transaction.atomic():
                sale = form.save(commit=False)
                sale.created_by = request.user
                calculate_order_totals(sale, subtotal)
                sale.save()
                formset.instance = sale
                saved_items = formset.save(commit=False)
                for item in saved_items:
                    item.sale = sale
                    item.save()
                for deleted_item in formset.deleted_objects:
                    deleted_item.delete()
                for item in sale.items.select_related('product'):
                    product = Product.objects.select_for_update().get(pk=item.product.pk)
                    product.stock_quantity -= item.quantity
                    product.save(update_fields=['stock_quantity'])
                    create_stock_movement(
                        product,
                        StockMovement.MovementType.SALE,
                        item.quantity,
                        item.unit_price,
                        sale.invoice_number,
                        request.user,
                        notes=f'Sale to {sale.customer.get_full_name() or sale.customer.username}',
                    )
                initial_payment = form.cleaned_data.get('initial_payment')
                if initial_payment and initial_payment > ZERO_MONEY:
                    Payment.objects.create(
                        party_type=Payment.PartyType.CUSTOMER,
                        direction=Payment.Direction.RECEIVED,
                        customer=sale.customer,
                        sale_order=sale,
                        payment_date=sale.sale_date,
                        amount=initial_payment,
                        method=Payment.Method.CASH,
                        reference=sale.invoice_number,
                        notes='Initial sale payment',
                        created_by=request.user,
                    )
            messages.success(request, f'Sale invoice {sale.invoice_number} created.')
            return redirect('sale_detail', pk=sale.pk)
    return render(request, 'erp/sale_form.html', {'form': form, 'formset': formset, 'title': 'Create Sale Invoice'})


@staff_required
def sale_detail(request, pk):
    sale = get_object_or_404(CustomerSale.objects.select_related('customer').prefetch_related('items__product', 'payments'), pk=pk)
    return render(request, 'erp/sale_detail.html', {'sale': sale})


@staff_required
def sale_cancel(request, pk):
    if request.method != 'POST':
        return redirect('sale_detail', pk=pk)
    sale = get_object_or_404(CustomerSale.objects.prefetch_related('items__product'), pk=pk)
    if sale.status == CustomerSale.Status.CANCELLED:
        return redirect('sale_detail', pk=pk)
    with transaction.atomic():
        for item in sale.items.select_related('product'):
            product = Product.objects.select_for_update().get(pk=item.product.pk)
            product.stock_quantity += item.quantity
            product.save(update_fields=['stock_quantity'])
            create_stock_movement(
                product,
                StockMovement.MovementType.REVERSAL,
                item.quantity,
                item.unit_price,
                sale.invoice_number,
                request.user,
                notes='Sale cancellation stock reversal',
            )
        sale.status = CustomerSale.Status.CANCELLED
        sale.save(update_fields=['status'])
    messages.success(request, f'{sale.invoice_number} cancelled and dispatched stock restored.')
    return redirect('sale_detail', pk=pk)


@staff_required
def production_list(request):
    batches = ProductionBatch.objects.select_related('product').prefetch_related('ingredients__product')
    status = request.GET.get('status', '')
    query = request.GET.get('q', '').strip()
    if status:
        batches = batches.filter(status=status)
    if query:
        batches = batches.filter(batch_number__icontains=query)
    return render(request, 'erp/production_list.html', {'batches': batches, 'status': status, 'query': query, 'status_choices': ProductionBatch.Status.choices})


@staff_required
def production_create(request):
    form = ProductionBatchForm(request.POST or None)
    formset = BatchIngredientFormSet(request.POST or None)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            batch = form.save(commit=False)
            batch.created_by = request.user
            batch.save()
            formset.instance = batch
            formset.save()
        messages.success(request, f'Production batch {batch.batch_number} planned.')
        return redirect('production_detail', pk=batch.pk)
    return render(request, 'erp/production_form.html', {'form': form, 'formset': formset, 'title': 'Plan Production Batch'})


@staff_required
def production_detail(request, pk):
    batch = get_object_or_404(ProductionBatch.objects.select_related('product').prefetch_related('ingredients__product', 'quality_checks'), pk=pk)
    return render(request, 'erp/production_detail.html', {'batch': batch})


@staff_required
def production_complete(request, pk):
    if request.method != 'POST':
        return redirect('production_detail', pk=pk)
    batch = get_object_or_404(ProductionBatch.objects.prefetch_related('ingredients__product'), pk=pk)
    try:
        actual_quantity = Decimal(request.POST.get('actual_quantity', '0'))
    except Exception:
        actual_quantity = ZERO_QUANTITY
    if batch.status not in [ProductionBatch.Status.PLANNED, ProductionBatch.Status.IN_PRODUCTION]:
        messages.warning(request, 'This batch cannot be completed.')
        return redirect('production_detail', pk=pk)
    if actual_quantity <= ZERO_QUANTITY:
        messages.error(request, 'Enter a valid actual output quantity.')
        return redirect('production_detail', pk=pk)

    try:
        with transaction.atomic():
            locked_batch = ProductionBatch.objects.select_for_update().get(pk=batch.pk)
            for ingredient in locked_batch.ingredients.select_related('product'):
                product = Product.objects.select_for_update().get(pk=ingredient.product.pk)
                if product.stock_quantity < ingredient.quantity:
                    raise ValueError(f'Insufficient stock for {product.name}. Available: {quantity(product.stock_quantity)}')
            for ingredient in locked_batch.ingredients.select_related('product'):
                product = Product.objects.select_for_update().get(pk=ingredient.product.pk)
                product.stock_quantity -= ingredient.quantity
                product.save(update_fields=['stock_quantity'])
                create_stock_movement(
                    product,
                    StockMovement.MovementType.CONSUMPTION,
                    ingredient.quantity,
                    ingredient.unit_cost,
                    locked_batch.batch_number,
                    request.user,
                    batch=locked_batch,
                )
            output_product = Product.objects.select_for_update().get(pk=locked_batch.product.pk)
            output_product.stock_quantity += actual_quantity
            output_product.save(update_fields=['stock_quantity'])
            create_stock_movement(
                output_product,
                StockMovement.MovementType.PRODUCTION_IN,
                actual_quantity,
                locked_batch.material_cost / actual_quantity,
                locked_batch.batch_number,
                request.user,
                batch=locked_batch,
            )
            locked_batch.actual_quantity = actual_quantity
            locked_batch.expiry_date = locked_batch.production_date + timedelta(days=output_product.shelf_life_days)
            locked_batch.status = ProductionBatch.Status.COMPLETED
            locked_batch.save(update_fields=['actual_quantity', 'expiry_date', 'status'])
    except ValueError as error:
        messages.error(request, str(error))
        return redirect('production_detail', pk=pk)

    messages.success(request, f'Batch {locked_batch.batch_number} completed and inventory updated.')
    return redirect('production_detail', pk=pk)


@staff_required
def quality_list(request):
    checks = QualityCheck.objects.select_related('batch', 'product', 'checked_by')
    result = request.GET.get('result', '')
    if result:
        checks = checks.filter(result=result)
    return render(request, 'erp/quality_list.html', {'checks': checks, 'result': result, 'result_choices': QualityCheck.Result.choices})


@staff_required
def quality_create(request):
    form = QualityCheckForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        check = form.save(commit=False)
        check.checked_by = request.user
        check.save()
        if check.batch and check.result == QualityCheck.Result.REJECT:
            check.batch.status = ProductionBatch.Status.QUALITY_HOLD
            check.batch.save(update_fields=['status'])
        messages.success(request, 'Quality check saved.')
        return redirect('quality_list')
    return render(request, 'erp/simple_form.html', {'form': form, 'title': 'Record Quality Check', 'submit_label': 'Save Quality Check'})


@staff_required
def payment_list(request):
    payments = Payment.objects.select_related('vendor', 'customer', 'purchase_order', 'sale_order')
    party_type = request.GET.get('party_type', '')
    direction = request.GET.get('direction', '')
    if party_type:
        payments = payments.filter(party_type=party_type)
    if direction:
        payments = payments.filter(direction=direction)
    return render(request, 'erp/payment_list.html', {
        'payments': payments,
        'party_type': party_type,
        'direction': direction,
        'party_choices': Payment.PartyType.choices,
        'direction_choices': Payment.Direction.choices,
        'received_total': sum_field(payments.filter(direction=Payment.Direction.RECEIVED), 'amount'),
        'paid_total': sum_field(payments.filter(direction=Payment.Direction.PAID), 'amount'),
    })


@staff_required
def payment_create(request):
    form = PaymentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        payment = form.save(commit=False)
        if payment.sale_order:
            payment.customer = payment.customer or payment.sale_order.customer
            payment.party_type = Payment.PartyType.CUSTOMER
            payment.direction = Payment.Direction.RECEIVED
        elif payment.purchase_order:
            payment.vendor = payment.vendor or payment.purchase_order.vendor
            payment.party_type = Payment.PartyType.VENDOR
            payment.direction = Payment.Direction.PAID
        elif payment.customer:
            payment.party_type = Payment.PartyType.CUSTOMER
            payment.direction = Payment.Direction.RECEIVED
        else:
            payment.party_type = Payment.PartyType.VENDOR
            payment.direction = Payment.Direction.PAID
        payment.created_by = request.user
        payment.save()
        messages.success(request, 'Payment recorded.')
        return redirect('payments')
    return render(request, 'erp/simple_form.html', {'form': form, 'title': 'Record Payment', 'submit_label': 'Save Payment'})


@staff_required
def expense_list(request):
    expenses = Expense.objects.all()
    category = request.GET.get('category', '')
    if category:
        expenses = expenses.filter(category=category)
    return render(request, 'erp/expense_list.html', {
        'expenses': expenses,
        'category': category,
        'categories': Expense.Category.choices,
        'total': sum_field(expenses, 'amount'),
    })


@staff_required
def expense_create(request):
    form = ExpenseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        expense = form.save(commit=False)
        expense.created_by = request.user
        expense.save()
        messages.success(request, 'Expense recorded.')
        return redirect('expenses')
    return render(request, 'erp/simple_form.html', {'form': form, 'title': 'Record Expense', 'submit_label': 'Save Expense'})


@staff_required
def expense_edit(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    form = ExpenseForm(request.POST or None, instance=expense)
    if request.method == 'POST' and form.is_valid():
        expense = form.save(commit=False)
        expense.created_by = request.user
        expense.save()
        messages.success(request, 'Expense updated.')
        return redirect('expenses')
    return render(request, 'erp/simple_form.html', {'form': form, 'title': 'Edit Expense', 'submit_label': 'Update Expense'})


def parse_report_dates(request):
    today = timezone.localdate()
    start = today.replace(day=1)
    end = today
    try:
        if request.GET.get('start_date'):
            start = date.fromisoformat(request.GET['start_date'])
        if request.GET.get('end_date'):
            end = date.fromisoformat(request.GET['end_date'])
    except ValueError:
        start = today.replace(day=1)
        end = today
    return start, end


def report_data(report_type, start, end):
    sales = CustomerSale.objects.filter(sale_date__range=(start, end)).exclude(status=CustomerSale.Status.CANCELLED).select_related('customer')
    purchases = PurchaseOrder.objects.filter(order_date__range=(start, end)).exclude(status=PurchaseOrder.Status.CANCELLED).select_related('vendor')
    collections = MilkCollection.objects.filter(collection_date__range=(start, end)).select_related('vendor')
    batches = ProductionBatch.objects.filter(production_date__range=(start, end)).select_related('product')
    expenses = Expense.objects.filter(expense_date__range=(start, end))
    payments = Payment.objects.filter(payment_date__range=(start, end)).select_related('vendor', 'customer')

    sales_total = sum_field(sales, 'total')
    purchase_total = sum_field(purchases, 'total')
    collection_total = sum_field(collections, 'total')
    expense_total = sum_field(expenses, 'amount')
    production_cost = production_material_cost(batches.filter(status=ProductionBatch.Status.COMPLETED))
    collection_qty = sum_quantity(collections, 'quantity')
    production_qty = sum_quantity(batches.filter(status=ProductionBatch.Status.COMPLETED), 'actual_quantity')

    all_sales_total = sum_field(CustomerSale.objects.exclude(status=CustomerSale.Status.CANCELLED), 'total')
    all_customer_receipts = sum_field(Payment.objects.filter(party_type=Payment.PartyType.CUSTOMER, direction=Payment.Direction.RECEIVED), 'amount')
    all_purchase_total = sum_field(PurchaseOrder.objects.exclude(status=PurchaseOrder.Status.CANCELLED), 'total')
    all_milk_total = sum_field(MilkCollection.objects.all(), 'total')
    all_vendor_payments = sum_field(Payment.objects.filter(party_type=Payment.PartyType.VENDOR, direction=Payment.Direction.PAID), 'amount')

    summary = [
        {'label': 'Sales Revenue', 'value': money(sales_total), 'tone': 'success'},
        {'label': 'Milk Procured', 'value': f'{quantity(collection_qty)} L', 'tone': 'info'},
        {'label': 'Production Output', 'value': f'{quantity(production_qty)} units', 'tone': 'primary'},
        {'label': 'Total Expenses', 'value': money(expense_total), 'tone': 'danger'},
        {'label': 'Customer Outstanding', 'value': money(all_sales_total - all_customer_receipts), 'tone': 'warning'},
        {'label': 'Vendor Outstanding', 'value': money(all_purchase_total + all_milk_total - all_vendor_payments), 'tone': 'purple'},
    ]

    if report_type == 'sales':
        columns = ['Date', 'Invoice', 'Customer', 'Status', 'Total', 'Paid', 'Balance']
        rows = [[sale.sale_date, sale.invoice_number, sale.customer.get_full_name() or sale.customer.username, sale.get_status_display(), sale.total, sale.paid_amount, sale.balance] for sale in sales]
    elif report_type == 'purchases':
        columns = ['Date', 'Order No.', 'Vendor', 'Status', 'Total', 'Paid', 'Balance']
        rows = [[order.order_date, order.order_number, order.vendor.vendorname, order.get_status_display(), order.total, order.paid_amount, order.balance] for order in purchases]
    elif report_type == 'production':
        columns = ['Date', 'Batch', 'Product', 'Planned', 'Actual', 'Status', 'Material Cost', 'Cost / Unit']
        rows = [[batch.production_date, batch.batch_number, batch.product.name, batch.planned_quantity, batch.actual_quantity, batch.get_status_display(), batch.material_cost, batch.cost_per_unit] for batch in batches]
    elif report_type == 'inventory':
        columns = ['SKU', 'Product', 'Category', 'Stock', 'Unit', 'Reorder Level', 'Stock Value', 'Status']
        rows = [[product.sku, product.name, product.category.name, product.stock_quantity, product.get_unit_display(), product.reorder_level, product.stock_value, 'Low Stock' if product.is_low_stock else 'Healthy'] for product in Product.objects.select_related('category').filter(is_active=True)]
    elif report_type == 'milk':
        columns = ['Date', 'Vendor', 'Session', 'Milk Type', 'Quantity', 'Fat %', 'SNF %', 'Rate', 'Total', 'Grade']
        rows = [[collection.collection_date, collection.vendor.vendorname, collection.get_session_display(), collection.get_milk_type_display(), collection.quantity, collection.fat_percent or '-', collection.snf_percent or '-', collection.rate, collection.total, collection.get_quality_grade_display()] for collection in collections]
    elif report_type == 'finance':
        columns = ['Type', 'Date', 'Party / Category', 'Method', 'Amount']
        rows = []
        for payment in payments:
            party = payment.vendor or payment.customer
            rows.append(['Payment', payment.payment_date, str(party), payment.get_method_display(), payment.amount])
        for expense in expenses:
            rows.append(['Expense', expense.expense_date, expense.get_category_display(), expense.get_payment_method_display(), expense.amount])
        rows.sort(key=lambda row: row[1], reverse=True)
    else:
        report_type = 'business'
        columns = ['Metric', 'Value']
        estimated_profit = sales_total - purchase_total - collection_total - production_cost - expense_total
        rows = [
            ['Sales Revenue', money(sales_total)],
            ['Purchase Spend', money(purchase_total)],
            ['Milk Procurement Spend', money(collection_total)],
            ['Production Material Cost', money(production_cost)],
            ['Operating Expenses', money(expense_total)],
            ['Estimated Gross Profit', money(estimated_profit)],
            ['Milk Collected', f'{quantity(collection_qty)} L'],
            ['Finished Goods Produced', f'{quantity(production_qty)} units'],
            ['Customer Outstanding', money(all_sales_total - all_customer_receipts)],
            ['Vendor Outstanding', money(all_purchase_total + all_milk_total - all_vendor_payments)],
        ]

    return {
        'type': report_type,
        'title': dict(ReportFilterForm.REPORT_TYPES).get(report_type, 'Business Summary'),
        'columns': columns,
        'rows': rows,
        'summary': summary,
    }


@staff_required
def reports(request):
    form = ReportFilterForm(request.GET or None)
    report_type = request.GET.get('report_type', 'business')
    start, end = parse_report_dates(request)
    report = report_data(report_type, start, end)
    return render(request, 'erp/reports.html', {
        'form': form,
        'report': report,
        'start': start,
        'end': end,
        'report_types': ReportFilterForm.REPORT_TYPES,
    })


@staff_required
def report_export(request):
    report_type = request.GET.get('report_type', 'business')
    start, end = parse_report_dates(request)
    report = report_data(report_type, start, end)
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="kakaji-milks-{report["type"]}-{start:%Y%m%d}-{end:%Y%m%d}.csv"'
    writer = csv.writer(response)
    writer.writerow([report['title']])
    writer.writerow([f'Period: {start:%d %b %Y} to {end:%d %b %Y}'])
    writer.writerow([])
    writer.writerow(report['columns'])
    for row in report['rows']:
        writer.writerow(row)
    return response
