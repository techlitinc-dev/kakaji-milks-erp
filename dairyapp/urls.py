from django.urls import include, path

from dairyapp import erp_views, views


urlpatterns = [
    path('', erp_views.home, name='home'),
    path('signup/', views.signup, name='signup'),
    path('accounts/', include('django.contrib.auth.urls')),
    path('customer-portal/', erp_views.customer_dashboard, name='customer_portal'),

    # Legacy milk ledger workflows
    path('legacy/addvendor/', views.addvendor, name='addvendor'),
    path('legacy/add_milk_category/', views.add_milk_category, name='add_milk_category'),
    path('legacy/allvendor/', views.allvendor, name='allvendor'),
    path('legacy/ledger/<int:pk>/', views.ledger, name='ledger'),
    path('legacy/ledger_save/', views.ledger_save, name='ledger_save'),
    path('legacy/ledger_delete/', views.ledger_delete, name='ledger_delete'),
    path('legacy/addcustomer/', views.addcustomer, name='addcustomer'),
    path('legacy/customer_milk_category/', views.customer_milk_category, name='customer_milk_category'),
    path('legacy/allcustomer/', views.allcustomer, name='allcustomer'),
    path('legacy/customer_ledger/<int:pk>/', views.customer_ledger, name='customer_ledger'),
    path('legacy/customer_ledger_save/', views.customer_ledger_save, name='customer_ledger_save'),
    path('legacy/customer_ledger_delete/', views.customer_ledger_delete, name='customer_ledger_delete'),
    path('Customer_page/', views.Customer_page, name='Customer_page'),

    # Kakaji Milks ERP
    path('products/', erp_views.product_list, name='product_list'),
    path('products/add/', erp_views.product_create, name='product_create'),
    path('products/<int:pk>/edit/', erp_views.product_edit, name='product_edit'),
    path('products/adjust-stock/', erp_views.stock_adjustment, name='stock_adjustment'),
    path('product-categories/add/', erp_views.category_create, name='category_create'),

    path('vendors/', erp_views.vendor_list, name='vendor_list'),
    path('vendors/add/', erp_views.vendor_create, name='vendor_create'),
    path('customers/', erp_views.customer_list, name='customer_list'),
    path('customers/add/', erp_views.customer_create, name='customer_create'),

    path('milk-collections/', erp_views.milk_collection_list, name='milk_collection_list'),
    path('milk-collections/add/', erp_views.milk_collection_create, name='milk_collection_create'),

    path('purchases/', erp_views.purchase_list, name='purchase_list'),
    path('purchases/add/', erp_views.purchase_create, name='purchase_create'),
    path('purchases/<int:pk>/', erp_views.purchase_detail, name='purchase_detail'),
    path('purchases/<int:pk>/receive/', erp_views.purchase_receive, name='purchase_receive'),
    path('purchases/<int:pk>/cancel/', erp_views.purchase_cancel, name='purchase_cancel'),

    path('sales/', erp_views.sale_list, name='sale_list'),
    path('sales/add/', erp_views.sale_create, name='sale_create'),
    path('sales/<int:pk>/', erp_views.sale_detail, name='sale_detail'),
    path('sales/<int:pk>/cancel/', erp_views.sale_cancel, name='sale_cancel'),

    path('production/', erp_views.production_list, name='production_list'),
    path('production/add/', erp_views.production_create, name='production_create'),
    path('production/<int:pk>/', erp_views.production_detail, name='production_detail'),
    path('production/<int:pk>/complete/', erp_views.production_complete, name='production_complete'),

    path('quality/', erp_views.quality_list, name='quality_list'),
    path('quality/add/', erp_views.quality_create, name='quality_create'),

    path('payments/', erp_views.payment_list, name='payments'),
    path('payments/add/', erp_views.payment_create, name='payment_create'),
    path('expenses/', erp_views.expense_list, name='expenses'),
    path('expenses/add/', erp_views.expense_create, name='expense_create'),
    path('expenses/<int:pk>/edit/', erp_views.expense_edit, name='expense_edit'),

    path('reports/', erp_views.reports, name='reports'),
    path('reports/export/', erp_views.report_export, name='report_export'),
]
