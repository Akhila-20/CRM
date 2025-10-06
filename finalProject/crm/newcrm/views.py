import json
import mimetypes
import os
from django.utils import timezone
from django.db.models import Count, Q
import razorpay
from django.core.mail import EmailMessage
from django.core.mail import send_mail
from django.shortcuts import render, redirect,get_object_or_404
from django.contrib import messages
from django.utils.crypto import get_random_string
from django.views.decorators.csrf import csrf_exempt

from .models import *
from django.http import HttpResponse, JsonResponse, Http404
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import io
from django.http import FileResponse
from django.utils.timezone import datetime
from .models import serviceRegistration
from reportlab.pdfgen import canvas

# ---------------------- LOGIN ----------------------
def login(request):
    if request.method == 'POST':
        x = request.POST.get('email')
        y = request.POST.get('password')
        try:
            data = UserLogin.objects.get(email=x)
        except UserLogin.DoesNotExist:
            return render(request, 'login.html', {'error': 'Username is incorrect'})

        if data.password == y:
            if data.status == 1:   # customer
                request.session['cuid'] = x
                return redirect('profile')
            elif data.status == 2:  # coordinator
                if data.mode == 'active':
                    request.session['coid'] = x
                    return redirect('profile1')
                else:
                    messages.info(request, 'Login failed, request is processing...')
                    return render(request, 'login.html')
            else:  # admin
                request.session['aid'] = x
                return redirect('profile2')
        else:
            return render(request, 'login.html', {'error': 'Password is incorrect'})
    else:
        return render(request, 'login.html')

def customerOrders(request):
    # Assuming you store logged-in user’s email in session
    customer_email = request.session.get("cuid")
    cu_mail = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=cu_mail).first()

    if not customer_email:
        return render(request, "customerOrders.html", {"orders": [], "error": "Please log in first."})

    # Fetch orders by email
    orders = saleOrder.objects.filter(email=customer_email).order_by("-date")

    return render(request, "customerOrders.html", {"orders": orders, "email": customer_email,'customer':customer})
# ---------------------- CUSTOMER PROFILE ----------------------
from django.db.models import Sum
from django.utils.timezone import now

def profile(request):
    if 'cuid' in request.session:
        cu_mail = request.session['cuid']
        customer = customer_reg.objects.filter(cuMail=cu_mail).first()
        if not customer:
            return redirect('login')

        # Filter service tickets of this customer
        services = onlineRegistration.objects.filter(Email=cu_mail)
        pending_services_count = services.filter(ServiceStatus__iexact='Pending').count()
        completed_services_count = services.filter(ServiceStatus__iexact='Completed').count()

        # Payments data for chart (group by day)
        orders_qs = saleOrder.objects.filter(email=cu_mail, date__month=now().month)
        payments = []
        for order in orders_qs:
            payments.append({
                'date': order.date.strftime("%d-%b"),  # e.g., "22-Sep"
                'completed': 1 if order.payment_status.lower() == 'completed' else 0,
                'pending': 1 if order.payment_status.lower() == 'pending' else 0,
            })

        # Total counts for display
        completed_payments = sum(p['completed'] for p in payments)
        pending_payments = sum(p['pending'] for p in payments)

        context = {
            'customer': customer,
            'pending_services_count': pending_services_count,
            'completed_services_count': completed_services_count,
            'payments': payments,  # JS-friendly for charts
            'completed_payments': completed_payments,
            'pending_payments': pending_payments,
        }

        return render(request, 'cus_profile.html', context)
    else:
        return redirect('login')


# ---------------------- COORDINATOR PROFILE ----------------------
from django.db.models import Count
from django.utils.timezone import now
from django.db.models.functions import TruncDay

def profile1(request):
    if 'coid' in request.session:
        co_mail = request.session['coid']
        coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()

        # Count of pending and completed services this month
        services = serviceRegistration.objects.filter(TicketDate__month=now().month)
        pending_services_count = services.filter(ServiceStatus__iexact='Pending').count()
        completed_services_count = services.filter(ServiceStatus__iexact='Completed').count()

        # Payments data for chart (group by day)
        payments_qs = saleOrder.objects.filter(date__month=now().month)
        # Prepare JS-friendly data
        payments = []
        for p in payments_qs:
            payments.append({
                'date': p.date.strftime("%d-%b"),  # e.g., "22-Sep"
                'completed': 1 if p.payment_status.lower() == 'completed' else 0,
                'pending': 1 if p.payment_status.lower() == 'pending' else 0,
            })

        # Prepare total counts
        completed_payments = sum(p['completed'] for p in payments)
        pending_payments = sum(p['pending'] for p in payments)

        context = {
            'coordinator': coordinator,
            'pending_services_count': pending_services_count,
            'completed_services_count': completed_services_count,
            'payments': payments,  # JS-friendly
            'completed_payments': completed_payments,
            'pending_payments': pending_payments
        }

        return render(request, 'co_profile.html', context)
    else:
        return redirect('login')



# ---------------------- ADMIN PROFILE ----------------------
def profile2(request):
    if 'aid' in request.session:
        # Fetch all coordinators
        coordinators = coordinator_reg.objects.all()
        # Create a list to hold coordinator info with mode
        coordinator_list = []

        for co in coordinators:
            try:
                user_login = UserLogin.objects.get(email=co.coMail)
                mode = user_login.mode
            except UserLogin.DoesNotExist:
                mode = "N/A"  # fallback if no UserLogin found

            coordinator_list.append({
                'name': co.coName,
                'email': co.coMail,
                'phone': co.coPhone,
                'mode': mode
            })

        return render(request, 'admin.html', {'coordinators': coordinator_list})
    else:
        return redirect('login')

def activate_coordinator(request, email):
    if request.method == "POST":
        try:
            user = UserLogin.objects.get(email=email)
            user.mode = "active"
            user.save()
        except UserLogin.DoesNotExist:
            pass
    return redirect('profile2')


# ---------------------- LOGOUT ----------------------
def logout(request):
    request.session.flush()
    return redirect('login')


# ---------------------- REGISTRATION ----------------------
def selectUser(request):
    return render(request, 'select_user.html')


def regCoordinator(request):
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            phn = request.POST.get('phn')
            mail = request.POST.get('mail')
            password = request.POST.get('password')
            if coordinator_reg.objects.filter(coMail=mail).exists():
                return render(request, 'coordinator_reg.html', {'error': 'This username is already entered!'})
            data = coordinator_reg(coName=name, coMail=mail, coPhone=phn)
            data.save()
            data2 = UserLogin(email=mail, password=password, status=2, mode='inactive')
            data2.save()
            return render(request, 'coordinator_reg.html', {'msg': 'User successfully registered!'})
        except Exception as e:
            return render(request, 'coordinator_reg.html', {'error': f"Error registration: {e}"})
    else:
        return render(request, 'coordinator_reg.html')


def regCustomer(request):
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            phn = request.POST.get('phn')
            mail = request.POST.get('mail')
            password = request.POST.get('password')
            address = request.POST.get('address')
            gst = request.POST.get('gst') or "N/A"

            if customer_reg.objects.filter(cuMail=mail).exists():
                return render(request, 'customer_reg.html', {'error': 'This username is already entered!'})

            data = customer_reg(cuName=name, cuMail=mail, cuPhone=phn, cuAddress=address, cuGST=gst)
            data.save()
            data2 = UserLogin(email=mail, password=password, status=1, mode='active')
            data2.save()
            return render(request, 'customer_reg.html', {'msg': 'User successfully registered!'})
        except Exception as e:
            return render(request, 'customer_reg.html', {'error': f"Error registration: {e}"})
    else:
        return render(request, 'customer_reg.html')
def serviceReg(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    last_ticket = serviceRegistration.objects.last()
    next_ticket_no = (last_ticket.TicketNumber + 1) if last_ticket else 1
    today = timezone.now().date()
    if request.method == 'POST':
        try:
            CustomerName = request.POST.get('CustomerName')
            Product = request.POST.get('Product')
            SerialNumber = request.POST.get('SerialNumber')
            WarrantyType = request.POST.get('WarrantyType')
            ProductDetail = request.POST.get('ProductDetail')
            Accessories = request.POST.get('Accessories')
            NextCommunicationDate = request.POST.get('NextCommunicationDate')
            ReportedComplaint = request.POST.get('ReportedComplaint')
            DefectFound = request.POST.get('DefectFound')
            AssignedTo = request.POST.get('AssignedTo')
            ProductLocation = request.POST.get('ProductLocation')
            Details = request.POST.get('Details')
            Comments = request.POST.get('Comments')
            TicketDate = today
            data = serviceRegistration(CustomerName=CustomerName, Product=Product, SerialNumber=SerialNumber, WarrantyType=WarrantyType, ProductDetail=ProductDetail, Accessories=Accessories, NextCommunicationDate=NextCommunicationDate, ReportedComplaint=ReportedComplaint,DefectFound=DefectFound, AssignedTo=AssignedTo, ProductLocation=ProductLocation, Details=Details, Comments=Comments,TicketDate=TicketDate)
            data.save()
            return render(request, 'service_reg.html', {'msg': 'User successfully registered!'})
        except Exception as e:
            return render(request, 'customer_reg.html', {'error': f"Error registration: {e}"})
    else:
        return render(request, "service_reg.html", {
            "coordinator":coordinator,
            "next_ticket_no": next_ticket_no,
            "date": today
        })
def serviceReport(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    queryset = serviceRegistration.objects.all()
    filters_applied = False  # track if any filter is applied

    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    product = request.GET.get("product")
    location = request.GET.get("location")
    employee = request.GET.get("employee")
    warranty = request.GET.get("warranty")
    status = request.GET.get("service_status")
    customer = request.GET.get("customer_name")
    serial = request.GET.get("serial")
    ticket = request.GET.get("ticket_no")
    delivery = request.GET.get("delivery_status")

    if from_date:
        queryset = queryset.filter(TicketDate__gte=from_date)
        filters_applied = True
    if to_date:
        queryset = queryset.filter(TicketDate__lte=to_date)
        filters_applied = True
    if product:
        queryset = queryset.filter(Product__icontains=product)
        filters_applied = True
    if location:
        queryset = queryset.filter(ProductLocation__icontains=location)
        filters_applied = True
    if employee:
        queryset = queryset.filter(AssignedTo__icontains=employee)
        filters_applied = True
    if warranty:
        if warranty == "on":
            queryset = queryset.filter(WarrantyType__icontains="On Warranty")
        elif warranty == "out":
            queryset = queryset.filter(WarrantyType__icontains="Out of Warranty")
        filters_applied = True
    if status:
        queryset = queryset.filter(ServiceStatus__iexact=status)  # use a proper status field
        filters_applied = True
    if customer:
        queryset = queryset.filter(CustomerName__icontains=customer)
        filters_applied = True
    if serial:
        queryset = queryset.filter(SerialNumber__icontains=serial)
        filters_applied = True
    if ticket:
        queryset = queryset.filter(TicketNumber=ticket)
        filters_applied = True
    if delivery:
        queryset = queryset.filter(DeliveryStatus__iexact=delivery)  # better than Comments
        filters_applied = True

    # If no filters applied, return empty queryset
    if not filters_applied:
        queryset = serviceRegistration.objects.none()

    return render(request, "serviceReport.html", {"services": queryset,"coordinator":coordinator})

def service_pdf(request, pk):
    service = get_object_or_404(serviceRegistration, pk=pk)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()

    data = [
        ["Ticket Number", service.TicketNumber],
        ["Date", str(service.TicketDate)],
        ["Customer", service.CustomerName],
        ["Product", service.Product],
        ["Serial Number", service.SerialNumber],
        ["Warranty", service.WarrantyType],
        ["Complaint", service.ReportedComplaint],
        ["Defect Found", service.DefectFound],
        ["Assigned To", service.AssignedTo],
        ["Location", service.ProductLocation],
        ["Details", service.Details],
        ["Comments", service.Comments],
    ]

    table = Table(data, colWidths=[120, 350])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
    ]))

    story = [Paragraph("Service Report", styles["Heading1"]), table]
    doc.build(story)

    buffer.seek(0)
    return HttpResponse(buffer, content_type="application/pdf")
from django.shortcuts import render, get_object_or_404, redirect
from .models import serviceRegistration

from django.shortcuts import render, get_object_or_404, redirect
from .models import serviceRegistration

def edit_service(request, pk):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    service = get_object_or_404(serviceRegistration, pk=pk)

    if request.method == "POST":
        # update service with form data
        service.CustomerName = request.POST.get("CustomerName")
        service.Product = request.POST.get("Product")
        service.SerialNumber = request.POST.get("SerialNumber")
        service.WarrantyType = request.POST.get("WarrantyType")
        service.NextCommunicationDate = request.POST.get("NextCommunicationDate")
        service.ReportedComplaint = request.POST.get("ReportedComplaint")
        service.DefectFound = request.POST.get("DefectFound")
        service.ServiceStatus = request.POST.get("ServiceStatus")
        service.DeliveryStatus = request.POST.get("DeliveryStatus")

        service.save()
        return redirect("serviceReport")  # go back to report list after saving

    return render(request, "editReport.html", {"service": service,"coordinator":coordinator})



def addRemainder(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    return render(request,'addRemainder.html',{"coordinator":coordinator})
def createMessage(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        message_text = request.POST.get("message")
        attachment = request.FILES.get("attachment")  # optional

        if name and email and message_text:
            email_message = EmailMessage(
                subject=f"Message from {name}",
                body=message_text,
                from_email='sreepathmam12@gmail.com',
                to=[email],
            )

            # attach image if uploaded
            if attachment:
                # Read file content and attach with correct content_type
                email_message.attach(attachment.name, attachment.read(), attachment.content_type)

            try:
                email_message.send(fail_silently=False)
                sent_msg = SentMessage(
                    name=name,
                    email=email,
                    message=message_text,
                )
                if attachment:
                    sent_msg.attachment = attachment
                sent_msg.save()

                messages.success(request, "Email sent successfully with attachment!")
            except Exception as e:
                messages.error(request, f"Failed to send email: {e}")

            return redirect(createMessage)
    return render(request,'createMessage.html',{"coordinator":coordinator})
def emailHistory(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    emails = SentMessage.objects.all().order_by('-sent_at')
    return render(request, 'emailHistory.html', {'emails': emails,"coordinator":coordinator})
def download_attachment(request, pk):
    try:
        email = SentMessage.objects.get(pk=pk)
        if not email.attachment:
            raise Http404("No attachment found.")

        file_path = email.attachment.path
        file_name = os.path.basename(file_path)
        mime_type, _ = mimetypes.guess_type(file_path)

        with open(file_path, 'rb') as f:
            response = HttpResponse(f.read(), content_type=mime_type)
            response['Content-Disposition'] = f'attachment; filename="{file_name}"'
            return response

    except SentMessage.DoesNotExist:
        raise Http404("Email not found.")
def pendingPayment(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    pending_orders = saleOrder.objects.filter(payment_status="Pending").order_by("-date")
    return render(request, "pendingPayment.html", {"orders": pending_orders,"coordinator":coordinator})
def completedPayment(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    complete_orders = saleOrder.objects.filter(payment_status="Completed").order_by("-date")
    return render(request,'completedPayment.html',{'orders':complete_orders,"coordinator":coordinator})
def paymentHistory(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    orders = saleOrder.objects.all().order_by("-date")
    return render(request, "paymentHistory.html", {"orders":orders,"coordinator":coordinator})
def Receipt(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    return render(request,'Receipt.html',{"coordinator":coordinator})
def serviceHistory(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    service_status = request.GET.get("service_status")

    # Start with all records
    results = serviceRegistration.objects.all()

    # Apply filters if provided
    if from_date:
        results = results.filter(TicketDate__gte=from_date)
    if to_date:
        results = results.filter(TicketDate__lte=to_date)
    if service_status:
        results = results.filter(ServiceStatus=service_status)

    # If no filters, don't show results
    if not (from_date or to_date or service_status):
        results = None

    return render(request, "serviceHistory.html", {"results": results,"coordinator":coordinator})


def cusWiseReport(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    customer_name = request.GET.get("customer_name")

    # Start with all records
    results = serviceRegistration.objects.all()

    # Apply filters if values provided
    if from_date:
        results = results.filter(TicketDate__gte=from_date)
    if to_date:
        results = results.filter(TicketDate__lte=to_date)
    if customer_name:
        results = results.filter(CustomerName__icontains=customer_name)

    # If no filters applied, don't show any result
    if not any([from_date, to_date, customer_name]):
        results = None


    return render(request, "cusWiseReport.html",{"results":results,"coordinator":coordinator})


def deliveryReport(request):
    results = None  # Default: no results displayed
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    # Get GET parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    service_status = request.GET.get('service_status')
    delivery_status = request.GET.get('delivery_status')

    # Only filter if at least one field is provided
    if from_date or to_date or service_status or delivery_status:
        queryset = serviceRegistration.objects.all()

        # Filter by from_date
        if from_date:
            queryset = queryset.filter(TicketDate__gte=from_date)

        # Filter by to_date
        if to_date:
            queryset = queryset.filter(TicketDate__lte=to_date)

        # Filter by service_status
        if service_status:
            queryset = queryset.filter(ServiceStatus=service_status)

        # Filter by delivery_status
        if delivery_status:
            queryset = queryset.filter(DeliveryStatus=delivery_status)

        results = queryset

    return render(request, 'deliveryReport.html', {'results': results,"coordinator":coordinator})

def billReport(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    registrations = onlineRegistration.objects.all()
    return render(request,'billReport.html',{"registrations": registrations,"coordinator":coordinator})
def update_status(request, ticket_id):
    if request.method == "POST":
        registration = get_object_or_404(onlineRegistration, TicketNumber=ticket_id)
        registration.ServiceStatus = "Complete"
        registration.save()
    return redirect("billReport")
def upload_courier_slip(request, pk):
    if request.method == "POST" and request.FILES.get("slip"):
        service = get_object_or_404(serviceRegistration, pk=pk)
        service.CourierSlip = request.FILES["slip"]
        service.save()
    return redirect("deliveryReport")
def delivery_pdf(request, pk):
    service = get_object_or_404(serviceRegistration, pk=pk)
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)

    # PDF content
    p.drawString(100, 800, f"Delivery Report - Ticket {service.TicketNumber}")
    p.drawString(100, 770, f"Customer: {service.CustomerName}")
    p.drawString(100, 740, f"Service Status: {service.ServiceStatus}")
    p.drawString(100, 710, f"Delivery Status: {service.DeliveryStatus}")
    if service.CourierSlip:
        p.drawString(100, 680, f"Courier Slip: Uploaded")
    else:
        p.drawString(100, 680, f"Courier Slip: Not Uploaded")

    p.showPage()
    p.save()
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"delivery_{service.TicketNumber}.pdf")

def productCategoryView(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    query = request.POST.get("searchCategory", "")  # get search input
    if query:
        categories = ProductCategory.objects.filter(name__icontains=query).order_by("id")
    else:
        categories = ProductCategory.objects.all().order_by("id")
    return render(request, 'ProductCategory.html', {"categories": categories,"coordinator":coordinator})
def addCategory(request):
    if request.method == "POST":
        name = request.POST.get("categoryName")
        if name:
            ProductCategory.objects.get_or_create(name=name.strip())
    return redirect("productCategory")


def productList(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    search_query = request.POST.get("searchProduct")  # name of input in form
    if search_query:
        products = Product.objects.filter(name__icontains=search_query)
    else:
        products = Product.objects.all()

    categories = ProductCategory.objects.all()  # For add product modal
    context = {
        "products": products,
        "categories": categories,
        "coordinator":coordinator
    }
    return render(request, 'Product.html', context)


def addProduct(request):
    if request.method == "POST":
        name = request.POST.get("productName")
        category_id = request.POST.get("category")
        if name and category_id:
            category = ProductCategory.objects.get(id=category_id)
            Product.objects.create(name=name, category=category)
    return redirect("productList")


def Spares(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    query = request.GET.get("q")
    spares = SpareList.objects.all()
    if query:
        spares = spares.filter(Q(name__icontains=query))

    context = {
        "spares": spares,
        "products": Product.objects.all(),
        "coordinator":coordinator
    }
    return render(request, "Spares.html", context)


def add_spare(request):
    if request.method == "POST":
        name = request.POST.get("spareName")
        product_id = request.POST.get("product")
        category_id = request.POST.get("category")
        stock = request.POST.get("stock")

        product = Product.objects.get(id=product_id)
        category = ProductCategory.objects.get(id=category_id)

        SpareList.objects.create(
            name=name,
            product=product,
            category=category,
            stock=stock
        )
        return redirect("Spares")


def update_stock(request, spare_id):
    spare = get_object_or_404(SpareList, id=spare_id)
    if request.method == "POST":
        stock = request.POST.get("stock")
        if stock.isdigit():
            spare.stock = int(stock)
            spare.save()
    return redirect("Spares")
def search_spares(request):
    query = request.GET.get("q", "")
    spares = SpareList.objects.filter(name__icontains=query) if query else SpareList.objects.all()

    data = [
        {
            "id": s.id,
            "name": s.name,
            "product": s.product.name,
            "category": s.category.name,
            "stock": s.stock if s.stock > 0 else "Unavailable"
        }
        for s in spares
    ]
    return JsonResponse({"results": data})

def SaleOrder(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()

    return render(request, "saleOrder.html",{"coordinator":coordinator})

# Auto-fill customer details
def getCustomer(request):
    name = request.GET.get("name")
    try:
        customer = customer_reg.objects.get(cuName__iexact=name)
        data = {
            "address": customer.cuAddress,
            "gst": customer.cuGST,
            "phone": customer.cuPhone,
        }
        return JsonResponse({"status": "success", "data": data})
    except customer_reg.DoesNotExist:
        return JsonResponse({"status": "not_found"})

# Save billing data
@csrf_exempt
def saveOrder(request):
    if request.method == "POST":
        data = json.loads(request.body)

        # Create SaleOrder
        order_number = f"SO/{saleOrder.objects.count() + 1:03d}"
        cusEmail = data["customer"]["email"]
        order = saleOrder.objects.create(
            order_number=order_number,
            date=timezone.now(),
            cusName=data["customer"]["name"],
            cusAddress=data["customer"]["address"],
            email=data["customer"]["email"],
            cusGST=data["customer"]["gst"],
            cusphn=data["customer"]["phone"],
            ticket=data["customer"]["ticket"],
            total_price=data["total"],
        )

        # Add products
        for item in data["products"]:
            SaleOrderItem.objects.create(
                order=order,
                product=item["product"],
                rate=item["rate"],
                quantity=item["quantity"],
                amount=item["amount"],
            )

        return JsonResponse({"status": "success", "order_id": order.id})

    return JsonResponse({"status": "failed"})
def cusproductCategory(request):
    cu_mail = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=cu_mail).first()
    query = request.POST.get("searchCategory", "")  # get search input
    if query:
        categories = ProductCategory.objects.filter(name__icontains=query).order_by("id")
    else:
        categories = ProductCategory.objects.all().order_by("id")
    return render(request,'cusproductCategory.html',{"categories": categories,'customer':customer})
def cusproductList(request):
    cu_mail = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=cu_mail).first()
    search_query = request.POST.get("searchProduct")  # name of input in form
    if search_query:
        products = Product.objects.filter(name__icontains=search_query)
    else:
        products = Product.objects.all()

    categories = ProductCategory.objects.all()  # For add product modal
    context = {
        "products": products,
        "categories": categories,
        'customer':customer
    }
    return render(request,"cusproductList.html",context)
def cusSpares(request):
    cu_mail = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=cu_mail).first()
    search_query = request.POST.get("searchProduct")  # name of input in form
    if search_query:
        spares = SpareList.objects.filter(name__icontains=search_query)
    else:
        spares = SpareList.objects.all()

    categories = ProductCategory.objects.all()
    product = Product.objects.all()  # For add product modal
    context = {
        "spares": spares,
        "product": product,
        "categories": categories,
        'customer':customer
    }
    return render(request, 'cusSpares.html', context)
def cusserviceReg(request):
    x = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=x).first()
    last_ticket = onlineRegistration.objects.last()
    next_ticket_no = (last_ticket.TicketNumber + 1) if last_ticket else 1
    today = timezone.now().date()
    if request.method == 'POST':
        try:
            CustomerName = request.POST.get('CustomerName')
            contact = request.POST.get('contactNo')
            Product = request.POST.get('Product')
            SerialNumber = request.POST.get('SerialNumber')
            WarrantyType = request.POST.get('WarrantyType')
            ReportedComplaint = request.POST.get('ReportedComplaint')
            TicketDate = today
            UploadImages = request.FILES.get('UploadImages')  # handle file

            data = onlineRegistration(
                CustomerName=CustomerName,
                Contact=contact,
                Product=Product,
                SerialNumber=SerialNumber,
                WarrantyType=WarrantyType,
                ReportedComplaint=ReportedComplaint,
                TicketDate=TicketDate,
                Email=x,
                CourierSlip=UploadImages
            )
            data.save()
            return render(request, 'cusserviceReg.html', {'msg': 'User successfully registered!', 'customer': customer})
        except Exception as e:
            return render(request, 'cusserviceReg.html', {'error': f"Error registration: {e}", 'customer': customer})

    else:
        return render(request, "cusserviceReg.html", {
            "next_ticket_no": next_ticket_no,
            "date": today,
            'customer':customer
        })
client = razorpay.Client(auth=("rzp_test_SROSnyInFv81S4", "WIWYANkTTLg7iGbFgEbwj4BM"))

def pay(request):
    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        order = get_object_or_404(saleOrder, id=order_id)

        # amount in paise for Razorpay
        amount = int(order.total_price) * 100
        request.session['amount'] = amount
        request.session['order_id'] = order.id

        client = razorpay.Client(auth=("rzp_test_SROSnyInFv81S4", "WIWYANkTTLg7iGbFgEbwj4BM"))

        # Create Razorpay order
        razorpay_order = client.order.create({
            "amount": amount,
            "currency": "INR",
            "payment_capture": "1"  # auto capture
        })

        return render(request, "pay.html", {
            'order': order,
            'razorpay_order': razorpay_order,
            'amount': amount
        })

    return redirect('cuspaymentHistory')

import json
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse


@csrf_exempt
def payment_success(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        order = saleOrder.objects.get(id=data['order_id'])
        order.payment_status = 'Completed'
        order.save()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'failed'})

def cuspendingPayment(request):
    customer_email = request.session.get("cuid")
    cu_mail = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=cu_mail).first()

    if not customer_email:
        return render(request, "cuspendingPayment.html", {"orders": [], "error": "Please log in first."})

    # Fetch orders by email
    orders = saleOrder.objects.filter(email=customer_email,payment_status="Pending").order_by("-date")
    return render(request, "cuspendingPayment.html", {"orders": orders, "email": customer_email,'customer':customer})
def cuscompletedPayment(request):
    customer_email = request.session.get("cuid")
    cu_mail = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=cu_mail).first()
    if not customer_email:
        return render(request, "cuscompletedPayment.html", {"orders": [], "error": "Please log in first."})

    # Fetch orders by email
    orders = saleOrder.objects.filter(email=customer_email,payment_status="Completed").order_by("-date")
    return render(request, "cuscompletedPayment.html", {"orders": orders, "email": customer_email,'customer':customer})

def forgotPass(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            u = UserLogin.objects.get(email=email)
        except UserLogin.DoesNotExist:
            messages.error(request, "Email id not registered")
            return redirect('forgot')

        # Generate and save a unique token
        token = get_random_string(length=32)  # use longer, safer token
        PasswordResets.objects.create(user_details=u, token=token)

        # Send email with reset link
        reset_link = f'http://127.0.0.1:8000/reset/{token}'
        try:
            send_mail(
                'Reset Your Password',
                f'Click the link to reset your password: {reset_link}',
                'settings.EMAIL_HOST_USER',
                [email],
                fail_silently=False
            )
            messages.success(request, "Password reset link sent to your email")
        except:
            messages.error(request, "Network connection failed")
            return redirect('forgot')

    return render(request, 'forgotPass.html')


def reset_password(request, token):
    password_reset = get_object_or_404(PasswordResets, token=token)

    if request.method == 'POST':
        new_password = request.POST.get('newpassword')
        repeat_password = request.POST.get('cpassword')

        if new_password and new_password == repeat_password:
            user = password_reset.user_details
            user.password = new_password   #  You should hash this in real projects
            user.save()

            # Delete token after use
            password_reset.delete()

            messages.success(request, "Password updated successfully. Please login.")
            return redirect('login')
        else:
            messages.error(request, "Passwords do not match")

    return render(request, 'reset.html', {'token': token})

def coordinator_dashboard(request):
    today = timezone.now()
    current_month = today.month
    current_year = today.year

    # 1. Pending and completed services for this month
    service_counts = serviceRegistration.objects.filter(
        TicketDate__year=current_year,
        TicketDate__month=current_month
    ).values('ServiceStatus').annotate(total=Count('id'))

    pending_services = service_counts.filter(ServiceStatus="Pending").first()
    completed_services = service_counts.filter(ServiceStatus="Completed").first()

    pending_services_count = pending_services['total'] if pending_services else 0
    completed_services_count = completed_services['total'] if completed_services else 0

    # 2. Payment graph (group by date this month)
    payments = (
        saleOrder.objects.filter(date__year=current_year, date__month=current_month)
        .values("date")
        .annotate(
            completed=Count("id", filter=Q(payment_status="Completed")),
            pending=Count("id", filter=Q(payment_status="Pending")),
        )
        .order_by("date")
    )

    # 3. Payment counts
    payment_counts = saleOrder.objects.filter(
        date__year=current_year, date__month=current_month
    ).values("payment_status").annotate(total=Count("id"))

    completed_payments = next((p["total"] for p in payment_counts if p["payment_status"] == "Completed"), 0)
    pending_payments = next((p["total"] for p in payment_counts if p["payment_status"] == "Pending"), 0)

    context = {
        "pending_services_count": pending_services_count,
        "completed_services_count": completed_services_count,
        "payments": list(payments),
        "completed_payments": completed_payments,
        "pending_payments": pending_payments,
    }
    return render(request, "coordinator/dashboard.html", context)

def cusserviceReport(request):
    cu_mail = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=cu_mail).first()
    if 'cuid' not in request.session:
        return redirect('login')  # redirect if not logged in

    user_email = request.session['cuid']  # email of logged-in user
    user_tickets = onlineRegistration.objects.filter(Email=user_email)

    return render(request, "cusserviceReport.html", {"tickets": user_tickets,'customer':customer})

def cusserviceHistory(request):
    cu_mail = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=cu_mail).first()
    if 'cuid' not in request.session:
        return redirect('login')

    if request.method == 'POST':
        customer_name = request.POST.get('customer_name')
        product = request.POST.get('product')
        courier_name = request.POST.get('courier_name')
        courier_slip = request.FILES.get('courier_slip')
        contact_number = request.POST.get('contact_number')
        date = request.POST.get('date')
        issue = request.POST.get('issue')

        CourierService.objects.create(
            customer_name=customer_name,
            email=request.session['cuid'],   # logged-in email
            product=product,
            courier_name=courier_name,
            courier_slip=courier_slip,
            contact_number=contact_number,
            date=date,
            issue=issue
        )

        messages.success(request, "Courier Service saved successfully ✅")
        return redirect('cusserviceHistory')  # reload page after save

    return render(request, 'cusserviceHistory.html',{'customer':customer})


def coReport(request):
    co_mail = request.session['coid']
    coordinator = coordinator_reg.objects.filter(coMail=co_mail).first()
    if request.method == "POST":
        # Update status when button clicked
        courier_id = request.POST.get('courier_id')
        courier = get_object_or_404(CourierService, id=courier_id)
        courier.status = "Received"
        courier.save()
        return redirect('coReport')  # Refresh page

    # Get all courier records
    couriers = CourierService.objects.all()
    return render(request, 'coReport.html', {'couriers': couriers,"coordinator":coordinator})

def cusReport(request):
    cu_mail = request.session['cuid']
    customer = customer_reg.objects.filter(cuMail=cu_mail).first()
    couriers = CourierService.objects.all()
    return render(request, 'cusReport.html', {'couriers': couriers,'customer':customer})

def serviceReport2(request):
    queryset = serviceRegistration.objects.all()
    filters_applied = False  # track if any filter is applied

    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    product = request.GET.get("product")
    location = request.GET.get("location")
    employee = request.GET.get("employee")
    warranty = request.GET.get("warranty")
    status = request.GET.get("service_status")
    customer = request.GET.get("customer_name")
    serial = request.GET.get("serial")
    ticket = request.GET.get("ticket_no")
    delivery = request.GET.get("delivery_status")

    if from_date:
        queryset = queryset.filter(TicketDate__gte=from_date)
        filters_applied = True
    if to_date:
        queryset = queryset.filter(TicketDate__lte=to_date)
        filters_applied = True
    if product:
        queryset = queryset.filter(Product__icontains=product)
        filters_applied = True
    if location:
        queryset = queryset.filter(ProductLocation__icontains=location)
        filters_applied = True
    if employee:
        queryset = queryset.filter(AssignedTo__icontains=employee)
        filters_applied = True
    if warranty:
        if warranty == "on":
            queryset = queryset.filter(WarrantyType__icontains="On Warranty")
        elif warranty == "out":
            queryset = queryset.filter(WarrantyType__icontains="Out of Warranty")
        filters_applied = True
    if status:
        queryset = queryset.filter(ServiceStatus__iexact=status)  # use a proper status field
        filters_applied = True
    if customer:
        queryset = queryset.filter(CustomerName__icontains=customer)
        filters_applied = True
    if serial:
        queryset = queryset.filter(SerialNumber__icontains=serial)
        filters_applied = True
    if ticket:
        queryset = queryset.filter(TicketNumber=ticket)
        filters_applied = True
    if delivery:
        queryset = queryset.filter(DeliveryStatus__iexact=delivery)  # better than Comments
        filters_applied = True

    # If no filters applied, return empty queryset
    if not filters_applied:
        queryset = serviceRegistration.objects.none()

    return render(request, "serviceReport2.html", {"services": queryset})
