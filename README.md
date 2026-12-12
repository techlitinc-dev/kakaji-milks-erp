# Kakaji Milks ERP

A full dairy management and manufacturing ERP built with Python and Django. Kakaji Milks manages milk procurement, dairy production, inventory, quality, customer sales, payments, expenses, and management reporting from one glassmorphism dashboard.

## Core modules

- Executive dashboard with revenue, procurement, production, inventory, receivable, and payable KPIs
- Farmer and vendor management
- Milk collection with session, quantity, FAT, SNF, quality grade, rate, and raw-milk stock posting
- Product and raw-material inventory with stock valuation, reorder alerts, wastage, and audit movements
- Purchase orders with pending/received/cancelled workflows
- Production batch planning, ingredient recipes, output completion, expiry dates, and batch costing
- Quality checks for FAT, SNF, temperature, pH, microbial count, visual inspection, and release status
- Customer accounts and customer portal
- Sales invoices with tax, discount, stock dispatch, initial payments, cancellation, and reversal
- Vendor/customer payments and operating expenses
- Reports for business summary, sales, purchases, production, inventory, milk collection, and finance
- CSV export and print-ready report output
- Legacy milk ledger workflows from the original application

## Dairy product master data

The ERP automatically seeds categories and SKUs for common dairy operations:

- Raw milk and manufacturing inputs
- Pasteurized, toned, double-toned, and buffalo milk
- Curd, Greek yogurt, and lassi
- Butter and pure ghee
- Paneer and cheddar cheese
- Fresh cream and ice cream
- Skimmed milk powder and dairy whitener
- Packaging and culture materials

## Technology

- Python / Django
- SQLite
- Bootstrap 5
- Chart.js
- CSS glassmorphism with accessible contrast and responsive layouts

## Run locally

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

Open:

- ERP: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

## Useful routes

- `/products/` — inventory and products
- `/milk-collections/` — farmer milk procurement
- `/purchases/` — supplier purchase orders
- `/production/` — manufacturing batches
- `/quality/` — quality checks
- `/sales/` — customer invoices
- `/customers/` — CRM
- `/payments/` — receipts and supplier payments
- `/expenses/` — operating expenses
- `/reports/` — management reports and CSV export

## Copyright

© Kakaji Milks. All rights reserved.
