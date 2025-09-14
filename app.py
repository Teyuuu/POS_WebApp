from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from datetime import datetime, timedelta
import json

app = Flask(__name__)
app.secret_key = "your_secret_key_change_in_production"

# Enhanced in-memory "database" with more detailed structures
sales_data = [
    {
        "id": 1,
        "company": "ABC Corporation", 
        "product": "Premium Charcoal",
        "quantity": 50,
        "price_per_kg": 25.00,
        "amount": 1250.00,
        "payment_method": "Cash",
        "date": datetime.now() - timedelta(days=1)
    }
]

accounts_data = [
    {
        "id": 1,
        "company": "Supply Co Ltd",
        "contact_person": "John Manager",
        "phone": "09123456789",
        "invoice_number": "INV-001",
        "category": "Supplies",
        "priority": "High",
        "payable": 15000.00,
        "invoice_date": datetime.now() - timedelta(days=10),
        "due_date": datetime.now() + timedelta(days=5),
        "payment_terms": "Net 30",
        "description": "Raw materials for production",
        "status": "pending",
        "days_overdue": 0,
        "days_until_due": 5
    }
]

delivery_data = [
    {
        "id": 1,
        "company": "Quick Mart",
        "contact_person": "Store Manager",
        "phone": "09876543210",
        "product": "Ordinary Charcoal",
        "qty": 25,
        "priority": "Medium",
        "delivery_date": datetime.now() + timedelta(days=1),
        "delivery_time": "10:00",
        "driver": "Juan Delivery",
        "address": "123 Main St, Manila",
        "notes": "Call before delivery",
        "status": "Pending",
        "date": datetime.now()
    }
]

inventory_data = [
    {"id": 1, "product": "ordinary", "qty": 15},
    {"id": 2, "product": "special", "qty": 8},
    {"id": 3, "product": "premium", "qty": 3},
    {"id": 4, "product": "bbq", "qty": 0},
]

inventory_history = [
    {
        "date": datetime.now() - timedelta(days=1),
        "product": "ordinary",
        "action": "IN",
        "quantity": 20,
        "remaining_stock": 15,
        "notes": "Weekly restock"
    }
]

# Employee and attendance data
employees = [
    {"id": 1, "name": "John Doe", "position": "Manager"},
    {"id": 2, "name": "Jane Smith", "position": "Driver"}, 
    {"id": 3, "name": "Mike Johnson", "position": "Worker"}
]

attendance_logs = []
attendance_records = [
    {
        "date": datetime.now(),
        "employee_name": "John Doe",
        "time_in": datetime.now().replace(hour=8, minute=0),
        "time_out": datetime.now().replace(hour=17, minute=30),
        "hours_worked": 9.5,
        "is_late": False,
        "notes": "Normal shift"
    }
]

# Payment history
payment_history = []

def calculate_account_days(account):
    """Calculate days until due or overdue for accounts"""
    today = datetime.now().date()
    due_date = account['due_date']
    if isinstance(due_date, str):
        due_date = datetime.strptime(due_date, "%Y-%m-%d").date()
    elif isinstance(due_date, datetime):
        due_date = due_date.date()
    
    days_diff = (due_date - today).days
    account['days_until_due'] = max(0, days_diff)
    account['days_overdue'] = max(0, -days_diff)
    return account

@app.route("/dashboard")
def dashboard():
    total_sales = sum(s.get("amount", 0) for s in sales_data)
    total_inventory = sum(i.get("qty", 0) for i in inventory_data)
    total_payable = sum(a.get("payable", 0) for a in accounts_data)

    # Preprocess accounts_data for due status
    processed_accounts = []
    today = datetime.now().date()

    for acc in accounts_data:
        due_date_str = acc.get("due_date")
        due_date = None
        status = "Not Set"

        if due_date_str:
            try:
                due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
                days_diff = (due_date - today).days
                if days_diff < 0:
                    status = f"{due_date} (Overdue)"
                elif days_diff == 0:
                    status = f"{due_date} (Due Today)"
                else:
                    status = str(due_date)
            except Exception:
                status = "Invalid Date"

        processed_accounts.append({
            "company": acc.get("company"),
            "payable": acc.get("payable", 0),
            "due_status": status
        })

    return render_template(
        "dashboard.html",
        sales_data=sales_data,
        accounts_data=processed_accounts,  # ✅ send processed accounts
        delivery_data=delivery_data,
        inventory_data=inventory_data,
        total_sales=total_sales,
        total_inventory=total_inventory,
        total_payable=total_payable
    )

# SALES ROUTES
@app.route("/sales", methods=["GET", "POST"])
def sales():
    if request.method == "POST":
        company = request.form["company"]
        product = request.form.get("product", "Standard Charcoal")
        quantity = float(request.form.get("quantity", 1))
        price_per_kg = float(request.form.get("price_per_kg", 20.00))
        amount = quantity * price_per_kg
        payment_method = request.form.get("payment_method", "Cash")

        new_sale = {
            "id": len(sales_data) + 1,
            "company": company,
            "product": product,
            "quantity": quantity,
            "price_per_kg": price_per_kg,
            "amount": amount,
            "payment_method": payment_method,
            "date": datetime.now()
        }
        
        sales_data.append(new_sale)
        
        # Update inventory when sale is made
        for item in inventory_data:
            if item["product"].lower() in product.lower():
                if item["qty"] >= quantity:
                    item["qty"] -= quantity
                    inventory_history.append({
                        "date": datetime.now(),
                        "product": item["product"],
                        "action": "OUT",
                        "quantity": quantity,
                        "remaining_stock": item["qty"],
                        "notes": f"Sale to {company}"
                    })
                break
        
        flash("Sale recorded successfully!", "success")
        return redirect(url_for("sales"))

    # Calculate today's total
    today = datetime.now().date()
    total_today = sum(sale['amount'] for sale in sales_data 
                     if sale['date'].date() == today)

    return render_template("sales.html", 
                         sales_data=sales_data, 
                         total_today=total_today)

# ACCOUNTS ROUTES
@app.route("/accounts", methods=["GET", "POST"])
def accounts():
    # Calculate summary statistics
    total_payable = sum(acc['payable'] for acc in accounts_data if acc['status'] != 'paid')
    overdue_amount = sum(acc['payable'] for acc in accounts_data 
                        if acc['status'] != 'paid' and calculate_account_days(acc)['days_overdue'] > 0)
    due_soon_amount = sum(acc['payable'] for acc in accounts_data 
                         if acc['status'] != 'paid' and calculate_account_days(acc)['days_until_due'] <= 7)
    
    # Count alerts
    overdue_count = len([acc for acc in accounts_data 
                        if acc['status'] != 'paid' and calculate_account_days(acc)['days_overdue'] > 0])
    due_soon_count = len([acc for acc in accounts_data 
                         if acc['status'] != 'paid' and calculate_account_days(acc)['days_until_due'] <= 7])
    
    # Calculate paid this month
    this_month = datetime.now().replace(day=1)
    paid_this_month = sum(payment['amount'] for payment in payment_history 
                         if payment['date_paid'] >= this_month)
    
    # Update all accounts with day calculations
    for acc in accounts_data:
        calculate_account_days(acc)

    return render_template("accounts.html",
                         accounts_data=accounts_data,
                         payment_history=payment_history,
                         total_payable=total_payable,
                         overdue_amount=overdue_amount,
                         due_soon_amount=due_soon_amount,
                         paid_this_month=paid_this_month,
                         overdue_count=overdue_count,
                         due_soon_count=due_soon_count)

@app.route("/accounts/add", methods=["POST"])
def accounts_add():
    new_account = {
        "id": len(accounts_data) + 1,
        "company": request.form["company"],
        "contact_person": request.form.get("contact_person"),
        "phone": request.form.get("phone"),
        "invoice_number": request.form.get("invoice_number"),
        "category": request.form.get("category", "Other"),
        "priority": request.form.get("priority", "Medium"),
        "payable": float(request.form["payable"]),
        "invoice_date": datetime.strptime(request.form["invoice_date"], "%Y-%m-%d") if request.form.get("invoice_date") else None,
        "due_date": datetime.strptime(request.form["due_date"], "%Y-%m-%d"),
        "payment_terms": request.form.get("payment_terms"),
        "description": request.form.get("description"),
        "status": "pending"
    }
    
    accounts_data.append(new_account)
    flash("Account payable added successfully!", "success")
    return redirect(url_for("accounts"))

@app.route("/accounts/pay", methods=["POST"])
def accounts_pay():
    account_id = int(request.form["account_id"])
    
    # Find and update account
    for account in accounts_data:
        if account['id'] == account_id:
            account['status'] = 'paid'
            
            # Record payment history
            payment_history.append({
                "date_paid": datetime.strptime(request.form["payment_date"], "%Y-%m-%d"),
                "company": account['company'],
                "invoice_number": account.get('invoice_number'),
                "amount": account['payable'],
                "payment_method": request.form.get("payment_method", "Cash"),
                "notes": request.form.get("notes")
            })
            break
    
    flash("Payment recorded successfully!", "success")
    return redirect(url_for("accounts"))

# DELIVERY ROUTES
@app.route("/delivery", methods=["GET", "POST"])
def delivery():
    # Calculate statistics
    stats = {
        "delivered": len([d for d in delivery_data if d['status'] == 'Delivered']),
        "pending": len([d for d in delivery_data if d['status'] == 'Pending']),
        "in_transit": len([d for d in delivery_data if d['status'] == 'In Transit']),
        "total": len(delivery_data)
    }
    
    return render_template("delivery.html", 
                         delivery_data=delivery_data,
                         stats=stats,
                         available_products=[item['product'] for item in inventory_data])

@app.route("/delivery/add", methods=["POST"])
def delivery_add():
    new_delivery = {
        "id": len(delivery_data) + 1,
        "company": request.form["company"],
        "contact_person": request.form.get("contact_person"),
        "phone": request.form.get("phone"),
        "product": request.form["product"],
        "qty": int(request.form["qty"]),
        "priority": request.form.get("priority", "Medium"),
        "delivery_date": datetime.strptime(request.form["delivery_date"], "%Y-%m-%d"),
        "delivery_time": request.form.get("delivery_time"),
        "driver": request.form.get("driver"),
        "address": request.form.get("address"),
        "notes": request.form.get("notes"),
        "status": "Pending",
        "date": datetime.now()
    }
    
    delivery_data.append(new_delivery)
    flash("Delivery scheduled successfully!", "success")
    return redirect(url_for("delivery"))

@app.route("/delivery/update", methods=["POST"])
def delivery_update():
    delivery_id = int(request.form["delivery_id"])
    new_status = request.form["status"]
    
    for delivery in delivery_data:
        if delivery['id'] == delivery_id:
            delivery['status'] = new_status
            break
    
    flash("Delivery status updated!", "success")
    return redirect(url_for("delivery"))

@app.route("/delivery/cancel", methods=["POST"])
def delivery_cancel():
    delivery_id = int(request.form["delivery_id"])

    for delivery in delivery_data:
        if delivery['id'] == delivery_id:
            delivery['status'] = "Cancelled"
            break

    flash("Delivery cancelled successfully!", "warning")
    return redirect(url_for("delivery"))


# INVENTORY ROUTES
@app.route("/inventory")
def inventory():
    return render_template("inventory.html",
                         inventory_data=inventory_data,
                         inventory_history=inventory_history[-10:])  # Last 10 entries

@app.route("/inventory/add", methods=["POST"])
def inventory_add():
    product = request.form["product"].strip().lower()
    qty = int(request.form["quantity"])

    # Check if product exists
    for item in inventory_data:
        if item["product"] == product:
            flash("Product already exists. Please restock instead.", "warning")
            return redirect(url_for("inventory"))

    new_item = {
        "id": len(inventory_data) + 1,
        "product": product,
        "qty": qty
    }
    inventory_data.append(new_item)

    # Record history
    inventory_history.append({
        "date": datetime.now(),
        "product": product,
        "action": "IN",
        "quantity": qty,
        "remaining_stock": qty,
        "notes": "New product added"
    })

    flash("New product added successfully!", "success")
    return redirect(url_for("inventory"))

@app.route("/inventory/update", methods=["POST"])
def inventory_update():
    product = request.form["product"].strip().lower()
    action = request.form["action"]
    qty = int(request.form["quantity"])

    for item in inventory_data:
        if item["product"] == product:
            if action == "restock":
                item["qty"] += qty
                inventory_history.append({
                    "date": datetime.now(),
                    "product": product,
                    "action": "IN",
                    "quantity": qty,
                    "remaining_stock": item["qty"],
                    "notes": "Restock"
                })
                flash(f"Restocked {qty} sacks of {product.capitalize()}!", "success")

            elif action == "consume":
                if item["qty"] >= qty:
                    item["qty"] -= qty
                    inventory_history.append({
                        "date": datetime.now(),
                        "product": product,
                        "action": "OUT",
                        "quantity": qty,
                        "remaining_stock": item["qty"],
                        "notes": "Stock consumed"
                    })
                    flash(f"Used {qty} sacks of {product.capitalize()}!", "success")
                else:
                    flash("Not enough stock to consume!", "danger")
            break

    return redirect(url_for("inventory"))

# ATTENDANCE ROUTES
@app.route("/attendance")
def attendance():
    # Today's logs
    today = datetime.now().date()
    todays_logs = [log for log in attendance_logs if log['timestamp'].date() == today]

    # Weekly summary (mock data - you'd calculate this from real data)
    weekly_summary = {
        "total_hours": 40,
        "days_present": 5,
        "avg_hours": 8.0,
        "overtime": 2,
        "late_count": 1
    }

    return render_template("attendance.html",
                         employees=employees,
                         todays_logs=todays_logs,
                         weekly_summary=weekly_summary,
                         attendance_records=attendance_records,
                         message=None,
                         message_type="info")

@app.route("/attendance/time-in", methods=["POST"])
def attendance_time_in():
    data = request.get_json()
    employee_id = int(data['employee_id'])
    timestamp = datetime.fromisoformat(data['timestamp'].replace('Z', '+00:00'))
    
    # Find employee name
    employee_name = next((emp['name'] for emp in employees if emp['id'] == employee_id), "Unknown")
    
    # Add to logs
    attendance_logs.append({
        "employee_id": employee_id,
        "employee_name": employee_name,
        "action": "Time In",
        "timestamp": timestamp
    })
    
    return jsonify({"success": True, "message": "Time in recorded"})

@app.route("/attendance/time-out", methods=["POST"])
def attendance_time_out():
    data = request.get_json()
    employee_id = int(data['employee_id'])
    timestamp = datetime.fromisoformat(data['timestamp'].replace('Z', '+00:00'))
    
    # Find employee name
    employee_name = next((emp['name'] for emp in employees if emp['id'] == employee_id), "Unknown")
    
    # Add to logs
    attendance_logs.append({
        "employee_id": employee_id,
        "employee_name": employee_name,
        "action": "Time Out",
        "timestamp": timestamp
    })
    
    return jsonify({"success": True, "message": "Time out recorded"})

# ALERTS ROUTE
@app.route("/alerts")
def alerts():
    alerts_data = []
    today = datetime.now().date()
    now = datetime.now()

    # Accounts Payable Alerts
    for acc in accounts_data:
        due_date = acc["due_date"]

        # Handle if due_date is string
        if isinstance(due_date, str):
            try:
                due_date = datetime.strptime(due_date, "%Y-%m-%d").date()
            except ValueError:
                continue  # skip if invalid format
        elif isinstance(due_date, datetime):
            due_date = due_date.date()

        if due_date <= today:
            alerts_data.append({
                "type": "Accounts Payable",
                "message": f"{acc['company']} is OVERDUE! (Deadline: {due_date})",
                "priority": "high",
                "date": now
            })
        elif (due_date - today).days == 1:
            alerts_data.append({
                "type": "Accounts Payable",
                "message": f"{acc['company']} is due tomorrow (Deadline: {due_date})",
                "priority": "medium",
                "date": now
            })

    # Inventory Alerts
    for item in inventory_data:
        if item["qty"] == 0:
            alerts_data.append({
                "type": "Inventory",
                "message": f"{item['product'].capitalize()} Charcoal is OUT OF STOCK!",
                "priority": "high",
                "date": now
            })
        elif item["qty"] < 5:
            alerts_data.append({
                "type": "Inventory",
                "message": f"{item['product'].capitalize()} Charcoal is running low ({item['qty']} left)",
                "priority": "medium",
                "date": now
            })

    # Delivery Alerts
    for delivery in delivery_data:
        if delivery["status"].lower() != "delivered":
            alerts_data.append({
                "type": "Delivery",
                "message": f"Pending delivery for {delivery['company']} ({delivery['product']}, Qty: {delivery['qty']})",
                "priority": "low",
                "date": now
            })

    return render_template("alerts.html", alerts_data=alerts_data)



@app.route("/alerts/dismiss", methods=["POST"])
def dismiss_alert():
    alert_id = int(request.form["alert_id"])
    # Just for demo: remove alert by index
    # Later you could store alerts in DB with "read" flag instead
    if 0 <= alert_id < len(alerts_data_global):
        alerts_data_global.pop(alert_id)
    flash("Alert dismissed!", "info")
    return redirect(url_for("alerts"))



# Context processor for alert count in sidebar
@app.context_processor
def inject_alert_count():
    alert_count = 0
    today = datetime.now().date()

    # Count overdue/due soon accounts
    for acc in accounts_data:
        if acc['status'] != 'paid':
            calculate_account_days(acc)
            if acc['days_overdue'] > 0 or acc['days_until_due'] <= 7:
                alert_count += 1

    # Count low/out of stock items
    for item in inventory_data:
        if item["qty"] <= 5:
            alert_count += 1

    # Count pending deliveries
    for delivery in delivery_data:
        if delivery["status"].lower() not in ["delivered", "cancelled"]:
            alert_count += 1

    return dict(alert_count=alert_count)

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)