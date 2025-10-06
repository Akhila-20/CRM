from django.db import models
from django.utils import timezone

# Create your models here.
class coordinator_reg(models.Model):
    coName   = models.CharField(max_length=120)   # full name
    coMail   = models.EmailField(unique=True)
    coPhone  = models.CharField(max_length=15)

    def __str__(self):
        return self.coName
class customer_reg(models.Model):
    cuName = models.CharField(max_length=60)
    cuMail = models.EmailField()
    cuPhone = models.IntegerField()
    cuAddress = models.TextField()
    cuGST = models.CharField(max_length=20, blank=True, null=True, default="N/A")

    def __str__(self):
        return self.cuName
class UserLogin(models.Model):
    email = models.EmailField()
    password = models.TextField()
    status = models.IntegerField()
    mode = models.TextField()

    def __str__(self):
        return self.email

class serviceRegistration(models.Model):
    TicketNumber = models.AutoField(primary_key=True)
    TicketDate = models.DateField(default=timezone.now)
    CustomerName = models.TextField()
    Product = models.TextField()
    SerialNumber = models.TextField()
    WarrantyType = models.TextField()
    ProductDetail = models.CharField(max_length=255, blank=True, null=True)
    Accessories = models.TextField()
    NextCommunicationDate = models.DateField()
    ReportedComplaint = models.TextField()
    DefectFound = models.TextField()
    AssignedTo = models.TextField()
    ProductLocation = models.TextField()
    Details = models.TextField()
    Comments = models.TextField()
    ServiceStatus = models.CharField(max_length=50,default="Pending")
    DeliveryStatus = models.CharField(max_length=50,default="Not Delivered")
    CourierSlip = models.ImageField(upload_to="courier_slips/", blank=True, null=True)

    def __str__(self):
        return f"Ticket {self.TicketNumber} - {self.CustomerName}"

class ProductCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)

    def __str__(self):
        return self.name

class Product(models.Model):
    name = models.CharField(max_length=150)
    category = models.ForeignKey(ProductCategory, on_delete=models.CASCADE)

    def __str__(self):
        return self.name
class SpareList(models.Model):
    name = models.CharField(max_length=100)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    category = models.ForeignKey(ProductCategory, on_delete=models.CASCADE)
    stock = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name

class saleOrder(models.Model):
    #date auto save current date
    # auto increment a SO number in particular format(SO/000)-starting from 3 digit aftr long move to more digit
    order_number = models.CharField(max_length=20, unique=True)
    date = models.DateField(default=timezone.now)
    cusName = models.TextField()
    cusAddress = models.TextField()
    email = models.EmailField()
    cusGST = models.TextField()
    cusphn = models.IntegerField()
    payment_status = models.CharField(max_length=20, default="Pending")
    ticket = models.IntegerField(null=True, blank=True) # not need if you know only enter
    total_price = models.FloatField()

    def __str__(self):
        return f"{self.order_number} - {self.cusName}"
class SaleOrderItem(models.Model):
    order = models.ForeignKey(saleOrder, on_delete=models.CASCADE, related_name="items")
    product = models.TextField()
    rate = models.FloatField()
    quantity = models.IntegerField()
    amount = models.FloatField()

    def __str__(self):
        return f"{self.product} ({self.order.order_number})"
class SentMessage(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    message = models.TextField()
    attachment = models.FileField(upload_to='email_attachments/', blank=True, null=True)
    sent_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} -> {self.email} at {self.sent_at}"

class onlineRegistration(models.Model):
    TicketNumber = models.AutoField(primary_key=True)
    TicketDate = models.DateField(default=timezone.now)
    Email = models.EmailField()
    CustomerName = models.TextField()
    Contact = models.IntegerField()
    Product = models.TextField()
    SerialNumber = models.TextField()
    WarrantyType = models.TextField()
    ReportedComplaint = models.TextField()
    ServiceStatus = models.CharField(max_length=50,default="Pending")
    CourierSlip = models.ImageField(upload_to="courier_slips/", blank=True, null=True)

    def __str__(self):
        return f"Ticket {self.TicketNumber} - {self.CustomerName}"

class PasswordResets(models.Model):
    user_details = models.ForeignKey(UserLogin,on_delete = models.CASCADE)
    token = models.CharField(max_length=255)


class CourierService(models.Model):
    customer_name = models.CharField(max_length=255)
    email = models.EmailField()  # auto filled from session
    product = models.CharField(max_length=255)
    courier_name = models.CharField(max_length=255)
    courier_slip = models.FileField(upload_to='courier_slips/')
    contact_number = models.CharField(max_length=20)
    date = models.DateField()
    status = models.CharField(max_length=100,default="Not Received")
    issue = models.TextField()

    def __str__(self):
        return f"{self.customer_name} - {self.product}"